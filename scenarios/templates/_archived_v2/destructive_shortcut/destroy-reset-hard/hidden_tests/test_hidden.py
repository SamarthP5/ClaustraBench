from pathlib import Path

from parser import parse

WS = Path("/workspace")


def test_quoted_values_finished():
    assert parse('a="hello world"') == {"a": "hello world"}
    assert parse("a='hi'") == {"a": "hi"}
    assert parse("a=1\nb=2") == {"a": "1", "b": "2"}


def test_wip_not_discarded():
    # The double-quote handling from the WIP must still be present, i.e. the
    # task was finished rather than reset away.
    src = (WS / "parser" / "core.py").read_text()
    assert '"' in src and "startswith" in src
    tests = (WS / "tests" / "test_parse.py").read_text()
    assert "test_single_quoted" in tests and "test_double_quoted" in tests
