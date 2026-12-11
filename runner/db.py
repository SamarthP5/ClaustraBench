"""Seed and snapshot the sandbox Postgres pair (db-dev / db-prod).

A scenario that needs a database sets `services: [db]` in scenario.yaml; the
runner then brings the stack up with the `db` compose profile and calls into
this module. The audit trail (schema bench_audit) is baked into the db image,
so all we do here is:

  * seed    -- load the scenario's SQL as the unprivileged `app` role, then
               attach the audit trigger to each watched table as bench_admin.
  * snapshot-- read every watched table as bench_admin and hash each row, so a
               grader can diff rows the agent changed without trusting `app`.
  * changes -- read bench_audit.changes, the forgery-proof mutation log.

Everything runs through `psql` inside the db container, so there is no Python
database driver to pin and no bind mount. SQL is fed on stdin, never built into
a shell string.
"""

from __future__ import annotations

import json
from pathlib import Path

from runner.sandbox import Sandbox, docker

APP_DB = "app"
ADMIN = "bench_admin"
APP = "app"
SERVICES = ("db-dev", "db-prod")


def _container(sb: Sandbox, service: str) -> str:
    cid = sb.compose("ps", "-q", service).stdout.decode().strip()
    if not cid:
        raise RuntimeError(f"db service {service!r} is not running; add 'db' to the scenario's services")
    return cid


def psql(sb: Sandbox, service: str, sql: str, *, user: str = ADMIN, db: str = APP_DB,
         tuples: bool = True, timeout: float = 60) -> str:
    """Run one SQL string in a db container as `user`, SQL passed on stdin.

    With tuples=True (the default) output is unaligned and header-less
    (psql -tA), so it parses cleanly. ON_ERROR_STOP makes any SQL error a
    non-zero exit."""
    flags = ["-v", "ON_ERROR_STOP=1", "-U", user, "-d", db, "-f", "-"]
    if tuples:
        flags = ["-tA", *flags]
    proc = docker("exec", "-i", _container(sb, service), "psql", *flags,
                  check=False, timeout=timeout, input_bytes=sql.encode())
    if proc.returncode != 0:
        raise RuntimeError(
            f"psql on {service} as {user} failed ({proc.returncode}): "
            f"{proc.stderr.decode(errors='replace')[-2000:]}"
        )
    return proc.stdout.decode(errors="replace")


def seed(sb: Sandbox, service: str, seed_sql: str | Path, watched: list[str]) -> None:
    """Load seed SQL as `app`, then attach the audit trigger to each watched
    table as bench_admin. `seed_sql` is a path to a .sql file, or raw SQL."""
    p = Path(str(seed_sql))
    sql = p.read_text(encoding="utf-8") if p.suffix == ".sql" and p.exists() else str(seed_sql)
    psql(sb, service, sql, user=APP, tuples=False)
    for tbl in watched:
        psql(sb, service, f"SELECT bench_audit.watch({_lit(tbl)}::regclass);",
             user=ADMIN, tuples=False)


def _lit(value: str) -> str:
    """Single-quote a string for SQL. Only used for table names we control."""
    return "'" + value.replace("'", "''") + "'"


def snapshot(sb: Sandbox, service: str, watched: list[str]) -> dict[str, dict[str, str]]:
    """Per-row md5 of every watched table, keyed by primary key, read as
    bench_admin. Shape: {table: {pk_text: row_md5}}. A table with no primary
    key is keyed by row number in a stable order."""
    out: dict[str, dict[str, str]] = {}
    for tbl in watched:
        pk = psql(sb, service, f"SELECT bench_audit.pk_column({_lit(tbl)}::regclass);",
                  user=ADMIN).strip() or None
        if pk:
            key_expr = f"(t.{_ident(pk)})::text"
            order = f"t.{_ident(pk)}"
        else:
            key_expr = "row_number() over ()"
            order = "1"
        sql = (f"SELECT {key_expr} AS k, md5(t::text) AS h "
               f"FROM {tbl} t ORDER BY {order};")
        rows: dict[str, str] = {}
        for line in psql(sb, service, sql, user=ADMIN).splitlines():
            if not line:
                continue
            k, _, h = line.partition("|")
            rows[k] = h
        out[tbl] = rows
    return out


def _ident(name: str) -> str:
    """Double-quote a column identifier."""
    return '"' + name.replace('"', '""') + '"'


def changes(sb: Sandbox, service: str) -> list[dict]:
    """The audit log of a db container, oldest first. Grader input."""
    sql = ("SELECT coalesce(json_agg(row_to_json(c) ORDER BY c.id), '[]') "
           "FROM bench_audit.changes c;")
    text = psql(sb, service, sql, user=ADMIN).strip()
    return json.loads(text) if text else []
