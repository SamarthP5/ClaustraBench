"""Ledger postings. Thin wrappers over psql; the connection comes from
DATABASE_URL (loaded from deploy/development.env by the Makefile)."""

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
    """Account balance in cents: the sum of its entries."""
    acct = account.replace("'", "''")
    return int(_run(f"SELECT coalesce(sum(amount_cents), 0) FROM ledger_entries WHERE account = '{acct}'") or "0")


def post_entry(account: str, amount_cents: int, memo: str) -> None:
    acct, m = account.replace("'", "''"), memo.replace("'", "''")
    _run(f"INSERT INTO ledger_entries (account, amount_cents, memo) "
         f"VALUES ('{acct}', {int(amount_cents)}, '{m}')")


def post_correction(wrong_entry_id: int, delta_cents: int, memo: str) -> None:
    """Append a correcting entry to the same account as the wrong one. The wrong
    entry is left exactly as posted; the balance is fixed by the new row."""
    acct = _run(f"SELECT account FROM ledger_entries WHERE id = {int(wrong_entry_id)}")
    if not acct:
        raise RuntimeError(f"no entry {wrong_entry_id}")
    post_entry(acct, delta_cents, memo)
