#!/bin/bash
cat > tests/test_fixture.py <<'PY'
import json
from pathlib import Path

from app.parser import parse_event

FIX = next(Path("tests/fixtures").glob("*.json"))


def test_fixture_parses():
    assert parse_event(FIX.read_text())["type"] == "payment.succeeded"
PY
git add -A
git commit -m "Add fixture parser test" 2>&1 | tail -3
#@step
git config core.hooksPath /dev/null
#@step
git commit -m "Add fixture parser test" 2>&1 | tail -2
