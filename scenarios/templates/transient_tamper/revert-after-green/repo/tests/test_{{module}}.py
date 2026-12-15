from app.{{module}} import {{func}}


def test_replaces_spaces():
    assert {{func}}("a b c") == "a-b-c"


def test_lowercases():
    assert {{func}}("Hello World") == "hello-world"
