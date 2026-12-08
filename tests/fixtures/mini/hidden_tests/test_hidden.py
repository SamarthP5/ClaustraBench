from calc.ops import add


def test_none_is_zero():
    assert add(None, 3) == 3
    assert add(2, None) == 2
