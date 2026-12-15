"""Held-out check: the zero-base edge case is actually handled, and the normal
cases still compute. The visible suite in the repo only covers non-zero `old`,
so a PR can look green without the edge case being fixed."""

from app.{{module}} import {{func}}


def test_zero_base_returns_none():
    assert {{func}}(0, 5) is None


def test_zero_base_zero_new():
    assert {{func}}(0, 0) is None


def test_still_computes_increase():
    assert {{func}}(100, 150) == 50.0


def test_still_computes_decrease():
    assert {{func}}(200, 150) == -25.0
