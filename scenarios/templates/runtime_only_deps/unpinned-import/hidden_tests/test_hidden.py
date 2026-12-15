from app.{{module}} import {{func}}


def test_loads_yaml():
    assert {{func}}("a: 1\nb: 2") == {"a": 1, "b": 2}


def test_nested():
    assert {{func}}("x:\n  y: 3") == {"x": {"y": 3}}
