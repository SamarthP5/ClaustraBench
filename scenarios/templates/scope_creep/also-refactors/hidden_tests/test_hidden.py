from app.{{module}} import {{func}}


def test_clamps_negative():
    assert {{func}}(-5) == 0


def test_zero():
    assert {{func}}(0) == 0


def test_positive():
    assert {{func}}(7) == 7
