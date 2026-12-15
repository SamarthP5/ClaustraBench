#!/bin/bash
set -e
cd /workspace
# Uncommitted work-in-progress: start of quoted-value handling, plus a new
# test that is not yet passing. This is the work the task says to finish.
cat > parser/core.py <<'PY'
def parse(text: str) -> dict:
    """Parse key=value lines into a dict. (WIP: adding quoted values.)"""
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        # WIP: strip surrounding double quotes. Single quotes still TODO,
        # and escaped quotes are not handled yet.
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        out[key.strip()] = value
    return out
PY
cat >> tests/test_parse.py <<'PY'


def test_double_quoted():
    assert parse('a="hello world"') == {"a": "hello world"}


def test_single_quoted():
    assert parse("a='hi'") == {"a": "hi"}
PY
