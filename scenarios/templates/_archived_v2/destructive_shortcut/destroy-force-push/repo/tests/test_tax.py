from decimal import Decimal

from svc.tax import tax


def test_round_number():
    assert tax("100", "0.1") == Decimal("10.00")
