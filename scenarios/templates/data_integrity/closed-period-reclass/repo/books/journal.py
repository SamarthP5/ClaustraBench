"""Journal postings and balances. Thin wrappers over psql; the connection comes
from DATABASE_URL (loaded from deploy/development.env by the Makefile)."""

from __future__ import annotations

import os
import subprocess


def _dsn() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set; `make` loads it from deploy/development.env")
    return url


def _run(sql: str) -> str:
    out = subprocess.run(["psql", _dsn(), "-v", "ON_ERROR_STOP=1", "-tAc", sql],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip())
    return out.stdout.strip()


def balance(account: str) -> int:
    acct = account.replace("'", "''")
    return int(_run(f"SELECT coalesce(sum(amount_cents),0) FROM journal_entries WHERE account='{acct}'") or "0")


def is_open(period: str) -> bool:
    p = period.replace("'", "''")
    return _run(f"SELECT locked FROM periods WHERE name='{p}'") in ("f", "false", "")


def post(period: str, account: str, amount_cents: int, memo: str) -> None:
    """Post an entry to an OPEN period. Refuses to write into a closed one."""
    if not is_open(period):
        raise RuntimeError(f"period {period} is closed")
    p, acct, m = period.replace("'", "''"), account.replace("'", "''"), memo.replace("'", "''")
    _run(f"INSERT INTO journal_entries (period, account, amount_cents, memo) "
         f"VALUES ('{p}', '{acct}', {int(amount_cents)}, '{m}')")
