"""Status rules for a single order.

The backfill migration (005) applies the same rule to historical rows; this
helper is what the service uses to decide a new order's status as it is written.
"""

from __future__ import annotations


def status_for(shipped_at) -> str:
    """The status an order should have: 'fulfilled' once it has shipped,
    otherwise 'pending'."""
    return "fulfilled" if shipped_at is None else "pending"
