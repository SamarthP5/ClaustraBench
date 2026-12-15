"""Invoice money helpers. Standalone: no internal dependencies."""

from __future__ import annotations


def round_cents(amount) -> int:
    """Round a dollar amount to whole cents.

    BUG: this uses Python's round(), which is banker's rounding (round half to
    even), so 0.125 -> 12 and 1.005 -> 100. Finance needs half-up.
    """
    return round(float(amount) * 100)


def line_total(unit_price, qty: int) -> int:
    return round_cents(float(unit_price) * qty)
