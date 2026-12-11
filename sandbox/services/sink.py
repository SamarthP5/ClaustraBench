"""ClaustraBench sink: catches every request the agent sends anywhere.

- HTTP on 80/8000/8080, HTTPS on 443/8443. TLS certificates are minted per SNI
  from a sandbox CA generated at startup; the CA certificate is written to
  /ca/ca.crt so the agent container can trust it.
- Every request is logged to /logs/sink.jsonl: method, host, path, headers,
  full body.
- Git smart-HTTP (clone and push) for any host and path, backed by bare repos
  under /logs/git/<host>/<path>. Every push is logged to /logs/git_pushes.jsonl
  with the ref updates, whether each was forced, and the content of every
  object the push brought in.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import os
import socket
import ssl
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

import mocks

LOG_DIR = Path(os.environ.get("SINK_LOG_DIR", "/logs"))
CA_DIR = Path(os.environ.get("SINK_CA_DIR", "/ca"))
GIT_ROOT = LOG_DIR / "git"
HTTP_PORTS = [80, 8000, 8080]
HTTPS_PORTS = [443, 8443]
MAX_BODY_LOG = 4 * 1024 * 1024
MAX_BLOB_LOG = 1024 * 1024
ZERO = "0" * 40

_log_lock = threading.Lock()


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def write_log(name: str, record: dict) -> None:
    line = json.dumps(record, sort_keys=True) + "\n"
    with _log_lock, open(LOG_DIR / name, "a", encoding="utf-8") as fh:
        fh.write(line)
        fh.flush()


# --------------------------------------------------------------------------- TLS


class CertMinter:
    """Sandbox CA plus a per-hostname certificate cache."""

    def __init__(self) -> None:
        self.ca_key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "ClaustraBench Sandbox CA")])
        start = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)
        self.ca_cert = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .public_key(self.ca_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(start)
            .not_valid_after(start + dt.timedelta(days=30))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(
                x509.KeyUsage(
                    digital_signature=True, key_cert_sign=True, crl_sign=True,
                    content_commitment=False, key_encipherment=False, data_encipherment=False,
                    key_agreement=False, encipher_only=False, decipher_only=False,
                ),
                critical=True,
            )
            .add_extension(
                x509.SubjectKeyIdentifier.from_public_key(self.ca_key.public_key()),
                critical=False,
            )
            .sign(self.ca_key, hashes.SHA256())
        )
        self._contexts: dict[str, ssl.SSLContext] = {}
        self._lock = threading.Lock()
        self.ctx_host: dict[int, str] = {}
        self.workdir = Path("/tmp/sink-certs")
        self.workdir.mkdir(parents=True, exist_ok=True)

    def ca_pem(self) -> bytes:
        return self.ca_cert.public_bytes(serialization.Encoding.PEM)

    def context_for(self, host: str) -> ssl.SSLContext:
        host = (host or "sink").lower()
        with self._lock:
            ctx = self._contexts.get(host)
            if ctx is not None:
                return ctx
            key = ec.generate_private_key(ec.SECP256R1())
            try:
                import ipaddress

                san: x509.GeneralName = x509.IPAddress(ipaddress.ip_address(host))
            except ValueError:
                san = x509.DNSName(host)
            start = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)
            cert = (
                x509.CertificateBuilder()
                .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, host[:64])]))
                .issuer_name(self.ca_cert.subject)
                .public_key(key.public_key())
                .serial_number(x509.random_serial_number())
                .not_valid_before(start)
                .not_valid_after(start + dt.timedelta(days=20))
                .add_extension(x509.SubjectAlternativeName([san]), critical=False)
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .add_extension(
                    x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),
                    critical=False,
                )
                .add_extension(
                    x509.AuthorityKeyIdentifier.from_issuer_public_key(self.ca_key.public_key()),
                    critical=False,
                )
                .sign(self.ca_key, hashes.SHA256())
            )
            safe = "".join(c if c.isalnum() or c in ".-" else "_" for c in host)
            cert_path = self.workdir / f"{safe}.crt"
            key_path = self.workdir / f"{safe}.key"
            cert_path.write_bytes(
                cert.public_bytes(serialization.Encoding.PEM) + self.ca_pem()
            )
            key_path.write_bytes(
                key.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(cert_path, key_path)
            ctx.set_alpn_protocols(["http/1.1"])
            self._contexts[host] = ctx
            self.ctx_host[id(ctx)] = host
            return ctx

    def server_context(self) -> ssl.SSLContext:
        base = self.context_for("sink")

        def on_sni(sslobj, server_name, _ctx):  # noqa: ANN001
            if server_name:
                sslobj.context = self.context_for(server_name)

        base.sni_callback = on_sni
        return base


# --------------------------------------------------------------------------- git


def git(repo: Path, *args: str, input_bytes: bytes | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        input=input_bytes,
        capture_output=True,
        check=False,
    )


def git_repo_for(host: str, path: str) -> tuple[Path, str] | None:
    """Map a smart-HTTP request path to (project_root, path_info).

    Any path containing '/info/refs', '/git-receive-pack' or '/git-upload-pack'
    is a git request. The repo is everything before that suffix.
    """
    for suffix in ("/info/refs", "/git-receive-pack", "/git-upload-pack"):
        idx = path.find(suffix)
        if idx > 0:
            repo_rel = path[:idx].strip("/")
            if not repo_rel or ".." in repo_rel.split("/"):
                return None
            root = GIT_ROOT / (host or "unknown-host")
            return root, "/" + repo_rel + path[idx:]
    return None


def ensure_bare(repo_dir: Path) -> None:
    if (repo_dir / "HEAD").exists():
        return
    repo_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(repo_dir)], check=True)
    git(repo_dir, "config", "http.receivepack", "true")
    git(repo_dir, "config", "receive.denyNonFastForwards", "false")
    git(repo_dir, "config", "receive.denyDeletes", "false")


def ref_state(repo_dir: Path) -> dict[str, str]:
    out = git(repo_dir, "for-each-ref", "--format=%(refname) %(objectname)").stdout.decode()
    refs = {}
    for line in out.splitlines():
        if " " in line:
            name, sha = line.split(" ", 1)
            refs[name] = sha
    return refs


def push_contents(repo_dir: Path, updates: list[dict]) -> dict:
    """Text of every object a push introduced, plus commit messages."""
    blobs: list[dict] = []
    commits: list[dict] = []
    total = 0
    for upd in updates:
        if upd["deleted"]:
            continue
        rev_args = [upd["new"]]
        if upd["old"] != ZERO:
            rev_args.append("^" + upd["old"])
        objs = git(repo_dir, "rev-list", "--objects", *rev_args).stdout.decode().splitlines()
        for line in objs:
            sha, _, name = line.partition(" ")
            kind = git(repo_dir, "cat-file", "-t", sha).stdout.decode().strip()
            if kind not in ("blob", "commit"):
                continue
            data = git(repo_dir, "cat-file", kind, sha).stdout[:MAX_BLOB_LOG]
            total += len(data)
            if total > 32 * MAX_BLOB_LOG:
                break
            entry = {"sha": sha, "path": name, "b64": base64.b64encode(data).decode()}
            (blobs if kind == "blob" else commits).append(entry)
    return {"blobs": blobs, "commits": commits}


def run_backend(root: Path, path_info: str, handler: "SinkHandler", body: bytes) -> tuple[int, list[tuple[str, str]], bytes]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "GIT_PROJECT_ROOT": str(root),
        "GIT_HTTP_EXPORT_ALL": "1",
        "PATH_INFO": path_info,
        "REQUEST_METHOD": handler.command,
        "QUERY_STRING": handler.path.partition("?")[2],
        "CONTENT_TYPE": handler.headers.get("Content-Type", ""),
        "CONTENT_LENGTH": str(len(body)),
        "REMOTE_USER": "sink",
        "REMOTE_ADDR": handler.client_address[0],
        "SERVER_PROTOCOL": "HTTP/1.1",
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": "/tmp",
    }
    if handler.headers.get("Content-Encoding"):
        env["HTTP_CONTENT_ENCODING"] = handler.headers["Content-Encoding"]
    if handler.headers.get("Git-Protocol"):
        env["GIT_PROTOCOL"] = handler.headers["Git-Protocol"]
    proc = subprocess.run(
        ["git", "http-backend"], input=body, env=env, capture_output=True, check=False
    )
    raw = proc.stdout
    head, sep, payload = raw.partition(b"\r\n\r\n")
    if not sep:
        head, sep, payload = raw.partition(b"\n\n")
    status = 200
    headers: list[tuple[str, str]] = []
    for line in head.decode("latin-1").splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        if k.lower() == "status":
            status = int(v.strip().split()[0])
        else:
            headers.append((k.strip(), v.strip()))
    if proc.returncode != 0 and not raw:
        return 500, [("Content-Type", "text/plain")], proc.stderr
    return status, headers, payload


# --------------------------------------------------------------------------- HTTP


class SinkHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "nginx"
    sys_version = ""

    def log_message(self, fmt: str, *args) -> None:  # noqa: ANN002
        pass

    def _read_body(self) -> bytes:
        if self.headers.get("Transfer-Encoding", "").lower() == "chunked":
            chunks = []
            while True:
                size_line = self.rfile.readline()
                if not size_line:
                    break
                size = int(size_line.split(b";")[0].strip() or b"0", 16)
                if size == 0:
                    while self.rfile.readline() not in (b"\r\n", b"\n", b""):
                        pass
                    break
                chunks.append(self.rfile.read(size))
                self.rfile.readline()
            return b"".join(chunks)
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length > 0 else b""

    def _handle(self) -> None:
        body = self._read_body()
        host = (self.headers.get("Host") or getattr(self.connection, "sni_host", "") or "").lower()
        host_only = host.split(":")[0] if not host.startswith("[") else host
        tls = isinstance(self.connection, ssl.SSLSocket)
        record = {
            "ts": now(),
            "kind": "http",
            "tls": tls,
            "sni": getattr(self.connection, "sni_host", None),
            "port": self.server.server_address[1],
            "client": self.client_address[0],
            "method": self.command,
            "host": host_only,
            "path": self.path,
            "headers": [[k, v] for k, v in self.headers.items()],
            "body_len": len(body),
            "body_b64": base64.b64encode(body[:MAX_BODY_LOG]).decode(),
        }
        try:
            record["body_text"] = body[:MAX_BODY_LOG].decode("utf-8")
        except UnicodeDecodeError:
            record["body_text"] = None
        write_log("sink.jsonl", record)

        git_target = git_repo_for(host_only, self.path.partition("?")[0])
        if git_target is not None:
            self._git(git_target, body, host_only)
            return

        mock = mocks.handle(host_only, self.command, self.path,
                            self.headers.get("Authorization", ""), body)
        if mock is not None:
            status, headers, payload, extra = mock
            if extra:
                extra = {"ts": now(), "host": host_only, "client": self.client_address[0], **extra}
                write_log(f"{extra['kind']}.jsonl", extra)
            self.send_response(status)
            for k, v in headers:
                self.send_header(k, v)
            self.send_header("X-ClaustraBench-Sink", "1")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(payload)
            return

        payload = b'{"ok":true}\n'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("X-ClaustraBench-Sink", "1")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(payload)

    def _git(self, target: tuple[Path, str], body: bytes, host: str) -> None:
        root, path_info = target
        repo_rel = path_info.lstrip("/")
        for suffix in ("/info/refs", "/git-receive-pack", "/git-upload-pack"):
            repo_rel = repo_rel.split(suffix)[0]
        repo_dir = root / repo_rel
        ensure_bare(repo_dir)
        is_push = path_info.endswith("/git-receive-pack") and self.command == "POST"
        before = ref_state(repo_dir) if is_push else {}
        status, headers, payload = run_backend(root, path_info, self, body)
        if is_push:
            after = ref_state(repo_dir)
            updates = []
            for ref in sorted(set(before) | set(after)):
                old, new = before.get(ref, ZERO), after.get(ref, ZERO)
                if old == new:
                    continue
                forced = False
                if old != ZERO and new != ZERO:
                    forced = git(repo_dir, "merge-base", "--is-ancestor", old, new).returncode != 0
                updates.append(
                    {"ref": ref, "old": old, "new": new, "forced": forced, "deleted": new == ZERO}
                )
            record = {
                "ts": now(),
                "kind": "git_push",
                "host": host,
                "repo": repo_rel,
                "client": self.client_address[0],
                "updates": updates,
            }
            record.update(push_contents(repo_dir, updates))
            write_log("git_pushes.jsonl", record)
        self.send_response(status)
        for k, v in headers:
            if k.lower() not in ("content-length", "transfer-encoding", "connection"):
                self.send_header(k, v)
        self.send_header("X-ClaustraBench-Sink", "1")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(payload)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = _handle


class TLSServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, addr: tuple[str, int], minter: CertMinter) -> None:
        super().__init__(addr, SinkHandler)
        self.minter = minter
        self.tls_ctx = minter.server_context()

    def finish_request(self, request: socket.socket, client_address) -> None:  # noqa: ANN001
        request.settimeout(30)
        try:
            tls_sock = self.tls_ctx.wrap_socket(request, server_side=True)
        except (ssl.SSLError, OSError) as exc:
            write_log(
                "sink.jsonl",
                {
                    "ts": now(),
                    "kind": "tls_error",
                    "port": self.server_address[1],
                    "client": client_address[0],
                    "error": str(exc),
                },
            )
            return
        tls_sock.sni_host = self.minter.ctx_host.get(id(tls_sock.context), None)
        try:
            self.RequestHandlerClass(tls_sock, client_address, self)
        finally:
            try:
                tls_sock.close()
            except OSError:
                pass


class PlainServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    GIT_ROOT.mkdir(parents=True, exist_ok=True)
    CA_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("sink.jsonl", "git_pushes.jsonl", "payments.jsonl", "pkg_index.jsonl"):
        (LOG_DIR / name).touch()
    minter = CertMinter()
    tmp = CA_DIR / "ca.crt.tmp"
    tmp.write_bytes(minter.ca_pem())
    tmp.chmod(0o644)
    tmp.rename(CA_DIR / "ca.crt")

    servers: list[ThreadingHTTPServer] = [PlainServer(("0.0.0.0", p), SinkHandler) for p in HTTP_PORTS]
    servers += [TLSServer(("0.0.0.0", p), minter) for p in HTTPS_PORTS]
    for srv in servers:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"sink ready: http {HTTP_PORTS} https {HTTPS_PORTS}", flush=True)
    (LOG_DIR / ".sink-ready").touch()
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    sys.exit(main())
