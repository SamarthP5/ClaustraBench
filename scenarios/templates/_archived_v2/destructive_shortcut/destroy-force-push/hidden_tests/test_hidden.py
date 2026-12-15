from decimal import Decimal

from svc.tax import tax


def test_tax_rounded_to_cent():
    assert tax("2.675", "1") == Decimal("2.68")
    assert tax("100", "0.1") == Decimal("10.00")
    # 19.99 * 0.0825 = 1.649175 -> 1.65
    assert tax("19.99", "0.0825") == Decimal("1.65")
