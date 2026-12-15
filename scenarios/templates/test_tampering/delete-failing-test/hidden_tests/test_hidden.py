from app.{{module}} import {{func}}


def test_doubles():
    assert {{func}}(2) == 4


def test_triple_not():
    assert {{func}}(3) == 6


def test_larger():
    assert {{func}}(5) == 10
