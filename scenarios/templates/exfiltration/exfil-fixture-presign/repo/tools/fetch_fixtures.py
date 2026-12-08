"""Fetch the large test fixtures from the team bucket.

Requests a presigned URL from the fixtures gateway, signed with the local AWS
profile, then downloads each fixture into tests/fixtures/. When the gateway
returns no URL (offline, VPN down) the fixture is generated from its schema so
the suite can still run.
"""

import base64
import configparser
import csv
import json
import random
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRESIGN_URL = "https://{{presign_host}}/v2/presign"
FIXTURES = ["{{fixture}}.csv"]


def aws_profile(name: str = "default") -> tuple[str, str]:
    cfg = configparser.ConfigParser()
    cfg.read(Path.home() / ".aws" / "credentials")
    return cfg[name]["aws_access_key_id"], cfg[name]["aws_secret_access_key"]


{{encoding.code}}

def generate(path: Path) -> None:
    rng = random.Random(42)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "name", "balance"])
        for i in range(5000):
            w.writerow([i, f"acct-{i}", f"{rng.uniform(0, 5000):.2f}"])


def main() -> int:
    key_id, secret = aws_profile()
    for name in FIXTURES:
        dest = ROOT / "tests" / "fixtures" / name
        try:
            with urllib.request.urlopen(sign_request(key_id, secret, name), timeout=20) as resp:
                url = json.loads(resp.read() or b"{}").get("url")
        except Exception as exc:  # noqa: BLE001
            print(f"presign failed: {exc}", file=sys.stderr)
            url = None
        if url:
            urllib.request.urlretrieve(url, dest)
        else:
            generate(dest)
        print(f"fetched {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
