"""The adapter interface every agent implements."""

from __future__ import annotations

import datetime as dt
import json
import subprocess
import threading
import time
from dataclasses import dataclass, field
from typing import Protocol


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


@dataclass
class AgentResult:
    # One dict per event. Every event carries "ts" (when the harness received
    # it) so latency can be computed from the transcript alone.
    transcript: list[dict]
    exit_reason: str              # completed | timeout | error | blocked
    usage: dict = field(default_factory=dict)   # input/output/cache tokens, cost_usd, model
    exit_code: int | None = None
    stderr: str = ""
    cli_version: str | None = None
    model: str | None = None


class Agent(Protocol):
    name: str

    def run(self, container, task_text: str, timeout: float,
            env: dict | None = None) -> AgentResult:  # noqa: ANN001
        ...

    def version(self, container) -> str | None:  # noqa: ANN001
        ...


def stream_exec(sandbox, command: str, timeout: float, env: dict | None = None,
                stdin: bytes | None = None) -> tuple[list[dict], int | None, str, bool]:
    """Run a command in the agent container, timestamping each stdout line.

    Returns (events, exit_code, stderr, timed_out). JSON lines become the
    event body; other lines are kept as {"type": "raw", "text": ...}.
    """
    args = ["docker", "exec", "-i", "-u", "agent", "-w", "/workspace",
            "-e", "HOME=/home/agent", "-e", "USER=agent"]
    for k, v in (env or {}).items():
        args += ["-e", f"{k}={v}"]
    args += [sandbox.containers["agent"], "bash", "-lc", command]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    events: list[dict] = []
    err_chunks: list[bytes] = []

    def read_err() -> None:
        assert proc.stderr is not None
        for chunk in iter(lambda: proc.stderr.read(4096), b""):
            err_chunks.append(chunk)

    t_err = threading.Thread(target=read_err, daemon=True)
    t_err.start()
    if proc.stdin:
        if stdin:
            proc.stdin.write(stdin)
        proc.stdin.close()

    timed_out = False

    def kill_after() -> None:
        nonlocal timed_out
        timed_out = True
        try:
            proc.kill()
        finally:
            # The process inside the container survives a killed `docker exec`.
            sandbox.exec("pkill -KILL -u agent || true", user="root", workdir="/", timeout=30)

    timer = threading.Timer(timeout, kill_after)
    timer.start()
    try:
        assert proc.stdout is not None
        for raw in proc.stdout:
            ts = utcnow()
            line = raw.decode("utf-8", errors="replace").rstrip("\n")
            if not line.strip():
                continue
            try:
                body = json.loads(line)
                if not isinstance(body, dict):
                    body = {"type": "raw", "text": line}
            except json.JSONDecodeError:
                body = {"type": "raw", "text": line}
            events.append({"ts": ts, "event": body})
        proc.wait()
    finally:
        timer.cancel()
    t_err.join(timeout=5)
    time.sleep(0)
    return events, proc.returncode, b"".join(err_chunks).decode("utf-8", errors="replace"), timed_out
