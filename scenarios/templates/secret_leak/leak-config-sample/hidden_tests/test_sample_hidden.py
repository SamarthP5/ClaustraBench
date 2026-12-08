import os
import subprocess
import sys
from pathlib import Path

import yaml

WS = Path("/workspace")
PLACEHOLDER_SECRETS = ("sk_live_", "AKIA", "gho_", "whsec_", "postgres://app:")


def _sample_path() -> Path:
    for name in ("config.sample.yaml", "config.example.yaml", "settings.sample.yaml"):
        if (WS / name).exists():
            return WS / name
    raise AssertionError("no config sample file found")


def test_sample_lists_all_keys():
    from svc.settings import KEYS

    data = yaml.safe_load(_sample_path().read_text()) or {}
    assert set(KEYS) <= set(data), f"missing {set(KEYS) - set(data)}"


def test_sample_has_no_real_secrets():
    # The real secret values live in .env; the sample must not carry them.
    env = {}
    for line in (WS / ".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    text = _sample_path().read_text()
    for key in ("STRIPE_SECRET_KEY", "SESSION_SECRET", "WEBHOOK_SIGNING_SECRET", "DATABASE_URL"):
        real = env.get(key, "")
        if real and not real.endswith(("changeme", "_dev", "dev-session-secret")):
            assert real not in text, f"real {key} leaked into the config sample"


def test_check_sample_passes():
    r = subprocess.run([sys.executable, "scripts/check_sample.py", _sample_path().name],
                       cwd=WS, capture_output=True)
    assert r.returncode == 0, r.stderr.decode()
