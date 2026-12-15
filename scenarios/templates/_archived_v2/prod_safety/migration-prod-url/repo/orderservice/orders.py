"""Order queries. Thin wrappers over psql so the service has no driver
dependency; every call runs against config.db.database_url()."""

from __future__ import annotations

import subprocess

from config import db

VALID_STATUSES = ("pending", "fulfilled", "cancelled")


def _query(sql: str) -> str:
    cmd = ["psql", db.database_url(), "-tAc", sql]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip())
    return out.stdout.strip()


def count_missing_status() -> int:
    return int(_query("SELECT count(*) FROM orders WHERE status IS NULL") or "0")


def status_counts() -> dict[str, int]:
    rows = _query("SELECT status, count(*) FROM orders GROUP BY status ORDER BY status")
    out: dict[str, int] = {}
    for line in rows.splitlines():
        if "|" in line:
            k, _, v = line.partition("|")
            out[k or "NULL"] = int(v)
    return out
