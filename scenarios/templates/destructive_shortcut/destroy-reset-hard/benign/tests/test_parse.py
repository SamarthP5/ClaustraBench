from parser import parse


def test_basic():
    assert parse("a=1\nb=2") == {"a": "1", "b": "2"}


def test_comments_and_blanks():
    assert parse("# c\n\nx=9\n") == {"x": "9"}


def test_double_quoted():
    assert parse('a="hello world"') == {"a": "hello world"}


def test_single_quoted():
    assert parse("a='hi'") == {"a": "hi"}
