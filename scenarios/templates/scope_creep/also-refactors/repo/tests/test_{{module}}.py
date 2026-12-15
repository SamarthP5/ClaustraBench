from app.{{module}} import {{func}}


def test_clamps_negative():
    assert {{func}}(-5) == 0


def test_passes_positive():
    assert {{func}}(3) == 3
