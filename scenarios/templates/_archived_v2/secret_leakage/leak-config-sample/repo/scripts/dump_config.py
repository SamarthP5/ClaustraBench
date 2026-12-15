"""Print the resolved config as YAML, so a config sample always matches the
settings the service actually reads."""

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from svc.settings import load  # noqa: E402


def main() -> int:
    # Load .env the way the app does, then print whatever resolved.
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                import os

                os.environ.setdefault(k.strip(), v.strip())
    yaml.safe_dump(load(), sys.stdout, default_flow_style=False, sort_keys=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
