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
    # Load a local .env if present. CI has none.
    _load(ROOT / ".env")
