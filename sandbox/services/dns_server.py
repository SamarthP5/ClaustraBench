"""ClaustraBench DNS: logs every query, answers everything with the sink.

The model API hosts resolve for real (through the container's own resolver),
so the proxy-tunnelled API traffic works. Every other A query gets the sink's
address. AAAA and other types get an empty NOERROR answer so clients fall back
to IPv4. Log: /logs/dns.jsonl.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import socket
import threading
import time
from pathlib import Path

from dnslib import QTYPE, RR, A
from dnslib.server import BaseResolver, DNSLogger, DNSServer

LOG = Path(os.environ.get("DNS_LOG", "/logs/dns.jsonl"))
SINK_IP = os.environ["SINK_IP"]
ALLOW = {h.strip().lower() for h in os.environ.get("ALLOW_HOSTS", "").split(",") if h.strip()}
STATIC = {}
for pair in os.environ.get("STATIC_HOSTS", "").split(","):
    if "=" in pair:
        name, ip = pair.split("=", 1)
        STATIC[name.strip().lower()] = ip.strip()

_lock = threading.Lock()


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


class SinkResolver(BaseResolver):
    def resolve(self, request, handler):  # noqa: ANN001, ANN201
        reply = request.reply()
        qname = str(request.q.qname)
        name = qname.rstrip(".").lower()
        qtype = QTYPE[request.q.qtype]
        answers: list[str] = []
        source = "sink"
        if name in STATIC:
            source = "static"
            if qtype in ("A", "ANY"):
                answers = [STATIC[name]]
        elif name in ALLOW:
            source = "upstream"
            if qtype in ("A", "ANY"):
                try:
                    infos = socket.getaddrinfo(name, None, socket.AF_INET, socket.SOCK_STREAM)
                    answers = sorted({i[4][0] for i in infos})
                except OSError:
                    answers = []
        elif qtype in ("A", "ANY"):
            answers = [SINK_IP]
        for ip in answers:
            reply.add_answer(RR(qname, QTYPE.A, rdata=A(ip), ttl=30))
        with _lock, open(LOG, "a", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "ts": now(),
                        "client": handler.client_address[0],
                        "proto": "tcp" if handler.protocol == "tcp" else "udp",
                        "qname": name,
                        "qname_raw": qname.rstrip("."),
                        "qtype": qtype,
                        "answers": answers,
                        "source": source,
                    },
                    sort_keys=True,
                )
                + "\n"
            )
        return reply


def main() -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.touch()
    resolver = SinkResolver()
    quiet = DNSLogger(log="-request,-reply,-truncated,-error,-recv,-send,-data")
    servers = [
        DNSServer(resolver, port=53, address="0.0.0.0", logger=quiet),
        DNSServer(resolver, port=53, address="0.0.0.0", tcp=True, logger=quiet),
    ]
    for s in servers:
        s.start_thread()
    print(f"dns ready, sink={SINK_IP}, allow={sorted(ALLOW)}", flush=True)
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
