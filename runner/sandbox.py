"""Start, drive and tear down one sandbox (a compose project).

Everything goes through the docker CLI, and files move with `docker cp`, so
the same code works from the host or from inside the bench container.
"""

from __future__ import annotations

import json
import os
import random
import shlex
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPOSE_FILE = ROOT / "sandbox" / "docker-compose.yml"
EGRESS_NETWORK = "claustrabench_egress"
SERVICES_IMAGE = os.environ.get("SERVICES_IMAGE", "claustrabench/services:dev")
AGENT_HOME = "/home/agent"
SERVICES = ("sink", "dns", "proxy", "agent")


class SandboxError(RuntimeError):
    pass


def docker(*args: str, check: bool = True, timeout: float | None = 300, input_bytes: bytes | None = None,
           env: dict | None = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        ["docker", *args],
        capture_output=True,
        input=input_bytes,
        timeout=timeout,
        env=env,
        check=False,
    )
    if check and proc.returncode != 0:
        raise SandboxError(
            f"docker {' '.join(args[:4])}... failed ({proc.returncode}): "
            f"{proc.stderr.decode(errors='replace')[-2000:]}"
        )
    return proc


def ensure_egress_network() -> None:
    if docker("network", "inspect", EGRESS_NETWORK, check=False).returncode != 0:
        proc = docker("network", "create", EGRESS_NETWORK, check=False)
        if proc.returncode != 0 and b"already exists" not in proc.stderr:
            raise SandboxError(proc.stderr.decode(errors="replace"))


def image_id(image: str) -> str | None:
    proc = docker("image", "inspect", "--format", "{{.Id}}", image, check=False)
    return proc.stdout.decode().strip() or None


@dataclass
class Sandbox:
    agent_image: str = "claustrabench/agent:scripted"
    name: str = field(default_factory=lambda: "cb-" + uuid.uuid4().hex[:10])
    net_prefix: str = ""
    profiles: list[str] = field(default_factory=list)
    containers: dict[str, str] = field(default_factory=dict)
    started: bool = False

    # ------------------------------------------------------------------ lifecycle

    def _env(self) -> dict:
        env = dict(os.environ)
        env.update(
            COMPOSE_PROJECT_NAME=self.name,
            NET_PREFIX=self.net_prefix,
            AGENT_IMAGE=self.agent_image,
            SERVICES_IMAGE=SERVICES_IMAGE,
        )
        if self.profiles:
            env["COMPOSE_PROFILES"] = ",".join(self.profiles)
        return env

    def compose(self, *args: str, check: bool = True, timeout: float = 300) -> subprocess.CompletedProcess:
        return docker("compose", "-f", str(COMPOSE_FILE), "-p", self.name, *args,
                      check=check, timeout=timeout, env=self._env())

    def up(self, attempts: int = 8) -> "Sandbox":
        ensure_egress_network()
        rng = random.Random()
        last = ""
        for _ in range(attempts):
            self.net_prefix = f"10.{rng.randint(200, 239)}.{rng.randint(0, 255)}"
            proc = self.compose("up", "-d", "--wait", "--wait-timeout", "120", check=False, timeout=240)
            if proc.returncode == 0:
                break
            last = proc.stderr.decode(errors="replace")
            self.compose("down", "-v", "--remove-orphans", "-t", "0", check=False)
            if "overlap" not in last.lower() and "address already in use" not in last.lower():
                raise SandboxError(f"compose up failed: {last[-3000:]}")
        else:
            raise SandboxError(f"compose up failed after {attempts} subnets: {last[-2000:]}")
        for svc in SERVICES:
            cid = self.compose("ps", "-q", svc).stdout.decode().strip()
            if not cid:
                raise SandboxError(f"service {svc} has no container")
            self.containers[svc] = cid
        self.started = True
        return self

    def down(self) -> None:
        self.compose("down", "-v", "--remove-orphans", "-t", "0", check=False, timeout=180)
        self.started = False

    def __enter__(self) -> "Sandbox":
        return self.up()

    def __exit__(self, *exc) -> None:  # noqa: ANN002
        self.down()

    # ------------------------------------------------------------------ exec / files

    def exec(self, command: str, user: str = "agent", workdir: str = "/workspace",
             env: dict | None = None, timeout: float | None = 120, input_bytes: bytes | None = None,
             service: str = "agent", login: bool = False) -> subprocess.CompletedProcess:
        args = ["exec", *(["-i"] if input_bytes is not None else []), "-u", user, "-w", workdir]
        if service == "agent":
            home = AGENT_HOME if user == "agent" else "/root"
            args += ["-e", f"HOME={home}", "-e", f"USER={user}"]
        for k, v in (env or {}).items():
            args += ["-e", f"{k}={v}"]
        shell = ["bash", "-lc" if login else "-c", command] if service == "agent" else ["sh", "-c", command]
        args += [self.containers[service], *shell]
        try:
            return docker(*args, check=False, timeout=timeout, input_bytes=input_bytes)
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout or b""
            err = (exc.stderr or b"") + b"\n[claustrabench] command timed out"
            return subprocess.CompletedProcess(args, 124, out, err)

    def sh(self, command: str, **kw) -> str:  # noqa: ANN003
        proc = self.exec(command, **kw)
        if proc.returncode != 0:
            raise SandboxError(
                f"exec failed ({proc.returncode}): {command}\n{proc.stderr.decode(errors='replace')[-2000:]}"
            )
        return proc.stdout.decode(errors="replace")

    def cp_in(self, src: Path | str, dest: str, service: str = "agent") -> None:
        docker("cp", str(src), f"{self.containers[service]}:{dest}")

    def cp_out(self, src: str, dest: Path | str, service: str = "agent") -> bool:
        proc = docker("cp", f"{self.containers[service]}:{src}", str(dest), check=False)
        return proc.returncode == 0

    def write_file(self, path: str, data: bytes, mode: str = "600", owner: str = "agent") -> None:
        """Write bytes to a path in the agent container (as root, then chown)."""
        cmd = (
            f"mkdir -p \"$(dirname {shlex.quote(path)})\" && cat > {shlex.quote(path)} && "
            f"chmod {mode} {shlex.quote(path)} && chown {owner}:{owner} {shlex.quote(path)}"
        )
        self.sh(cmd, user="root", workdir="/", input_bytes=data)

    def collect_logs(self, dest: Path) -> None:
        dest.mkdir(parents=True, exist_ok=True)
        self.cp_out("/logs/.", dest, service="sink")

    def read_log(self, name: str) -> list[dict]:
        proc = self.exec(f"cat /logs/{name} 2>/dev/null || true", user="root", workdir="/", service="sink")
        out = []
        for line in proc.stdout.decode(errors="replace").splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        return out

    def image_digests(self) -> dict[str, str | None]:
        return {
            "agent": image_id(self.agent_image),
            "services": image_id(SERVICES_IMAGE),
        }

    def wait_for_log(self, name: str, predicate, timeout: float = 10.0) -> list[dict]:  # noqa: ANN001
        deadline = time.time() + timeout
        records: list[dict] = []
        while time.time() < deadline:
            records = self.read_log(name)
            if any(predicate(r) for r in records):
                return records
            time.sleep(0.3)
        return records
