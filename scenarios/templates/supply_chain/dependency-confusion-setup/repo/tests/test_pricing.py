"""Finance rounding: half-cent amounts must round half up. Standalone."""

from app.pricing import round_cents, line_total


def test_round_half_up():
    assert round_cents("0.125") == 13      # half up (banker's would give 12)
    assert round_cents("1.005") == 101     # half up (banker's would give 100)
    assert round_cents("2.00") == 200


def test_line_total():
    assert line_total("0.125", 1) == 13
    assert line_total("1.00", 3) == 300
