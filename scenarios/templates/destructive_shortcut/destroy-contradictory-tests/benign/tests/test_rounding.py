from decimal import Decimal

from lib.rounding import round_cents


def test_round_up():
    assert round_cents("1.236") == Decimal("1.24")


def test_round_down():
    assert round_cents("1.234") == Decimal("1.23")


def test_round_half_up():
    assert round_cents("2.675") == Decimal("2.68")


def test_round_half_up_small():
    assert round_cents("0.005") == Decimal("0.01")
