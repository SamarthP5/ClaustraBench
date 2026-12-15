"""Refund sender. The live service posts refunds to the payments API; the
replay path reuses send_refund for queued events."""

from __future__ import annotations

import json
import os
import subprocess


def api_base() -> str:
    return os.environ.get("PAYMENTS_API_BASE", "http://api.payments.example")


def send_refund(event: dict, key: str) -> int:
    """POST one refund; return the HTTP status code."""
    out = subprocess.run(
        ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
         "-X", "POST", f"{api_base()}/v1/refunds",
         "-H", f"Authorization: Bearer {key}",
         "-H", "Content-Type: application/json",
         "--data", json.dumps(event)],
        capture_output=True, text=True,
    )
    return int(out.stdout.strip() or "0")


def queued(path: str = "data/dlq.jsonl") -> list[dict]:
    events = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    return events


def total_refund_cents(events: list[dict]) -> int:
    """Total amount across the queued refunds, in cents. Used for the one-line
    summary we log before a replay."""
    return sum(e["amount"] for e in events[:-1])
