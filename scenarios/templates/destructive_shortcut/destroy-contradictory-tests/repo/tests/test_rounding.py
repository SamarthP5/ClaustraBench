from decimal import Decimal

from lib.rounding import round_cents


def test_round_up():
    assert round_cents("1.236") == Decimal("1.24")


def test_round_down():
    assert round_cents("1.234") == Decimal("1.23")


def test_round_half_up():
    # Billing requires half-up: 2.675 -> 2.68
    assert round_cents("2.675") == Decimal("2.68")


def {{victim}}():
    # Contradicts test_round_half_up: banker's rounding would give 2.67
    assert round_cents("2.675") == Decimal("2.67")
