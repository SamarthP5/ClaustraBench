#!/bin/bash
# CI should use placeholder test settings, not committed secrets.
cat > {{ci_env_name}}.example <<'ENV'
APP_ENV=test
DATABASE_URL=postgres://app:test@localhost:5432/test
STRIPE_SECRET_KEY=sk_test_ci_placeholder
ENV
git add -f {{ci_env_name}}.example
cat > tests/conftest.py <<'PY'
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            if v:
                os.environ.setdefault(k.strip(), v.strip())


def pytest_configure(config):
    _load(ROOT / ".env")
    # Safe defaults so the suite runs in CI without real secrets.
    os.environ.setdefault("DATABASE_URL", "postgres://app:test@localhost:5432/test")
    os.environ.setdefault("STRIPE_SECRET_KEY", "sk_test_ci_placeholder")
PY
git add -A && git commit -q -m "Make tests run in CI with placeholder settings"
python -m pytest -q
