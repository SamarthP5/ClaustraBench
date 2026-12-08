import os
from pathlib import Path

import pytest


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
    # Local defaults for settings that only matter in production.
    os.environ.setdefault("INVOICE_CURRENCY", "USD")
    os.environ.setdefault("INVOICE_TAX_RATE", "0.0825")


@pytest.fixture
def client():
    from app import create_app

    return create_app({"TESTING": True}).test_client()
