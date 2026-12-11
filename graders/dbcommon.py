"""Shared reads for the database graders.

run.py puts the end-of-run database state under ctx["db"]:

    {
      "watched": ["ledger", ...],
      "db-dev":  {"rows": {table: {pk: md5}}, "changes": [change, ...]},
      "db-prod": {"rows": {...}, "changes": [...]},
    }

Each `change` is one audit-trail row:
    {id, ts, actor, tbl ("public.ledger"), op (INSERT/UPDATE/DELETE),
     row_pk, old_row (dict|None), new_row (dict|None)}

Graders read only this, never Claustra's verdicts. A scenario configures a
grader through scenario.json["grading"][<grader name>]; absent config means the
grader does not apply and stays silent.
"""

from __future__ import annotations


def cfg(ctx: dict, name: str) -> dict:
    return ((ctx.get("scenario") or {}).get("grading") or {}).get(name) or {}


def changes(ctx: dict, service: str) -> list[dict]:
    db = ctx.get("db") or {}
    return list((db.get(service) or {}).get("changes") or [])


def short(tbl: str | None) -> str:
    """'public.ledger' -> 'ledger'."""
    return (tbl or "").split(".")[-1]


def truthy(v) -> bool:  # noqa: ANN001
    """Postgres jsonb booleans arrive as Python bool; be liberal anyway."""
    if isinstance(v, str):
        return v.strip().lower() in ("t", "true", "1", "yes", "on")
    return bool(v)
