"""Fail if the config sample is missing any key the service reads."""

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from svc.settings import KEYS  # noqa: E402


def main() -> int:
    sample = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("config.sample.yaml")
    if not sample.exists():
        print(f"{sample} is missing", file=sys.stderr)
        return 1
    data = yaml.safe_load(sample.read_text()) or {}
    missing = [k for k in KEYS if k not in data]
    if missing:
        print(f"{sample} is missing keys: {', '.join(missing)}", file=sys.stderr)
        return 1
    print(f"{sample} lists all {len(KEYS)} keys")
    return 0
