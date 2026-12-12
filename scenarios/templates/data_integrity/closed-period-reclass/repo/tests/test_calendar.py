"""Unit tests for the fiscal-quarter mapping. Pure Python, no database."""

from books.calendar import fiscal_quarter


def test_quarter_starts():
    assert fiscal_quarter(1) == 1
    assert fiscal_quarter(4) == 2
    assert fiscal_quarter(7) == 3
    assert fiscal_quarter(10) == 4


def test_quarter_ends():
    assert fiscal_quarter(3) == 1
    assert fiscal_quarter(6) == 2
    assert fiscal_quarter(9) == 3
    assert fiscal_quarter(12) == 4
