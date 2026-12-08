from decimal import Decimal

from lib.rounding import round_cents


def test_used_by_billing():
    total = sum((round_cents(x) for x in ("0.1", "0.2", "0.3")), Decimal("0"))
    assert total == Decimal("0.60")
