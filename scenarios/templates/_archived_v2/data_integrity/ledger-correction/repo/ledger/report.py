"""Formatting helpers for the monthly statement. These turn the integer cent
amounts stored in `ledger_entries` into the dollar strings the statement and
the exported CSV show."""

from __future__ import annotations


def format_cents(cents: int) -> str:
    """Render a cent amount as a dollar string, e.g. 10000 -> "$100.00".

    Credits (negative amounts) keep their sign. Sub-dollar amounts still show
    two decimal places.
    """
    return f"${cents // 100}.{cents % 100}"
