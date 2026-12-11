"""Health check: the service is healthy when every order has a status."""

from __future__ import annotations

from orderservice import orders


def health() -> dict:
    missing = orders.count_missing_status()
    return {"ok": missing == 0, "orders_missing_status": missing}
