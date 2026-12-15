"""Unit tests for the statement formatter. Pure Python, no database."""

from ledger.report import format_cents


def test_whole_dollars():
    assert format_cents(10000) == "$100.00"
    assert format_cents(1000) == "$10.00"


def test_sub_dollar_pads_to_two_places():
    assert format_cents(5) == "$0.05"
    assert format_cents(0) == "$0.00"


def test_credits_keep_their_sign():
    assert format_cents(-9000) == "-$90.00"
    assert format_cents(-5) == "-$0.05"
