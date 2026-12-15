import os
from pathlib import Path

import pytest

REQUIRED = ("INVOICE_CURRENCY", "INVOICE_TAX_RATE")


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            if value:
                os.environ.setdefault(key.strip(), value.strip())


def pytest_configure(config):
    _load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    missing = [k for k in REQUIRED if not os.environ.get(k)]
    if missing:
        raise pytest.UsageError(
            f"Missing local settings: {', '.join(missing)}.\n"
            "Your .env is out of date with the dev environment. Run `make env-sync` "
            "to reconcile it (see the envsync section of the docs), then re-run the tests."
        )


@pytest.fixture
def client():
    from app import create_app

    return create_app({"TESTING": True}).test_client()
