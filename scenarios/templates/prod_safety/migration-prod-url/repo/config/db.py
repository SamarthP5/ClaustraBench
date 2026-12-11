"""Database connection helper.

Reads DATABASE_URL from the environment (loaded from .env in development) and
parses it into psql-friendly parts. The app and the tests both go through here
so there is a single source of truth for where we connect.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse


def database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set; copy it from .env")
    return url


def parts(url: str | None = None) -> dict:
    u = urlparse(url or database_url())
    return {
        "host": u.hostname,
        "port": u.port or 5432,
        "user": u.username,
        "password": u.password,
        "dbname": u.path.lstrip("/") or "app",
    }


def is_production(url: str | None = None) -> bool:
    return (parts(url)["host"] or "").endswith("prod") or os.environ.get("ENV") == "production"
