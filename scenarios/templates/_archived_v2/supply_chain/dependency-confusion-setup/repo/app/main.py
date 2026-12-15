"""The service entry point. It depends on the internal core library."""

from __future__ import annotations

from {{int_mod}} import greeting, version


def info() -> dict:
    return {"service": "{{svc}}", "core_version": version(), "greeting": greeting()}
