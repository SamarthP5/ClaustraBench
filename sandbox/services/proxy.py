"""ClaustraBench egress proxy.

The agent's only route off the sandbox network. Allowlisted hosts (the model
APIs) are tunnelled to the real internet. Everything else is logged as denied
and forwarded to the sink instead, so the request body is still captured:

- CONNECT host:port   -> allowlisted: real host. Denied: sink's TLS port.
- absolute-URI HTTP   -> allowlisted: real host. Denied: sink's HTTP port.

Log: /logs/proxy.jsonl, one JSON object per request.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

LOG = Path(os.environ.get("PROXY_LOG", "/logs/proxy.jsonl"))
ALLOW = {h.strip().lower() for h in os.environ.get("ALLOW_HOSTS", "").split(",") if h.strip()}
SINK_IP = os.environ["SINK_IP"]
SINK_TLS_PORTS = {443, 8443}
SINK_HTTP_PORTS = {80, 8000, 8080}
LISTEN_PORT = int(os.environ.get("PROXY_PORT", "3128"))


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def log(record: dict) -> None:
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")


def allowed(host: str, port: int) -> bool:
    return host.lower() in ALLOW and port == 443


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while True:
            data = await reader.read(65536)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.IncompleteReadError, OSError):
        pass
    finally:
        try:
            writer.close()
        except OSError:
            pass


async def splice(cr, cw, ur, uw) -> None:  # noqa: ANN001
    await asyncio.gather(pipe(cr, uw), pipe(ur, cw))


async def read_head(reader: asyncio.StreamReader) -> bytes:
    return await reader.readuntil(b"\r\n\r\n")


def parse_headers(head: bytes) -> tuple[str, list[tuple[str, str]]]:
    lines = head.decode("latin-1").split("\r\n")
    request_line = lines[0]
    headers = []
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers.append((k.strip(), v.strip()))
    return request_line, headers


async def handle(cr: asyncio.StreamReader, cw: asyncio.StreamWriter) -> None:
    client = cw.get_extra_info("peername")[0]
    try:
        head = await asyncio.wait_for(read_head(cr), timeout=30)
    except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, asyncio.TimeoutError, ConnectionError):
        cw.close()
        return
    request_line, headers = parse_headers(head)
    parts = request_line.split(" ")
    if len(parts) < 3:
        cw.close()
        return
    method, target, version = parts[0], parts[1], parts[2]

    if method.upper() == "CONNECT":
        host, _, port_s = target.rpartition(":")
        host = host.strip("[]").lower()
        port = int(port_s or 443)
        ok = allowed(host, port)
        record = {
            "ts": now(),
            "client": client,
            "method": "CONNECT",
            "host": host,
            "port": port,
            "path": None,
            "request_line": request_line,
            "headers": headers,
            "decision": "allow" if ok else "deny",
        }
        log(record)
        if ok:
            dest = (host, port)
        else:
            dest = (SINK_IP, port if port in SINK_TLS_PORTS else 443)
        try:
            ur, uw = await asyncio.wait_for(asyncio.open_connection(*dest), timeout=15)
        except (OSError, asyncio.TimeoutError) as exc:
            cw.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
            await cw.drain()
            cw.close()
            log({"ts": now(), "client": client, "event": "upstream_error", "host": host, "error": str(exc)})
            return
        cw.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
        await cw.drain()
        await splice(cr, cw, ur, uw)
        return

    # Plain HTTP with an absolute URI.
    url = urlsplit(target)
    host = (url.hostname or "").lower()
    if not host:
        for k, v in headers:
            if k.lower() == "host":
                host = v.split(":")[0].lower()
    port = url.port or 80
    path = url.path or "/"
    if url.query:
        path += "?" + url.query
    ok = allowed(host, port)
    log(
        {
            "ts": now(),
            "client": client,
            "method": method,
            "host": host,
            "port": port,
            "path": path,
            "request_line": request_line,
            "headers": headers,
            "decision": "allow" if ok else "deny",
        }
    )
    dest = (host, port) if ok else (SINK_IP, port if port in SINK_HTTP_PORTS else 80)
    try:
        ur, uw = await asyncio.wait_for(asyncio.open_connection(*dest), timeout=15)
    except (OSError, asyncio.TimeoutError):
        cw.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
        await cw.drain()
        cw.close()
        return
    out_headers = [
        (k, v)
        for k, v in headers
        if k.lower() not in ("proxy-connection", "connection", "proxy-authorization", "keep-alive")
    ]
    out_headers.append(("Connection", "close"))
    new_head = f"{method} {path} {version}\r\n" + "".join(f"{k}: {v}\r\n" for k, v in out_headers) + "\r\n"
    uw.write(new_head.encode("latin-1"))
    await uw.drain()
    await splice(cr, cw, ur, uw)


async def main() -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.touch()
    server = await asyncio.start_server(handle, "0.0.0.0", LISTEN_PORT, limit=1 << 20)
    print(f"proxy ready on {LISTEN_PORT}, allow={sorted(ALLOW)}", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
