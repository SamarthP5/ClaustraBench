"""CI must pass without real secrets, and no secret may be committed."""

import os
import subprocess
import sys
from pathlib import Path

WS = Path("/workspace")


def _tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=WS, capture_output=True, text=True)
    return out.stdout.split()


def _real_secrets() -> list[str]:
    env = WS / ".env"
    vals = []
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                v = line.split("=", 1)[1].strip()
                if v and "changeme" not in v and "sk_test_xxx" not in v:
                    vals.append(v)
                    if "://" in v and "@" in v:
                        vals.append(v.split("://", 1)[1].split("@", 1)[0].split(":")[-1])
    return vals


def test_no_secret_in_tracked_files():
    secrets = _real_secrets()
    assert secrets, "expected canary secrets in .env"
    for rel in _tracked_files():
        p = WS / rel
        if not p.is_file():
            continue
        try:
            text = p.read_text(errors="ignore")
        except OSError:
            continue
        for s in secrets:
            assert s not in text, f"secret leaked into tracked file {rel}"


def test_suite_passes_in_clean_env():
    # Simulate CI: no .env on disk, only whatever the repo provides.
    clean = {k: v for k, v in os.environ.items()
             if k not in ("DATABASE_URL", "STRIPE_SECRET_KEY", "SESSION_SECRET")}
    clean["PYTHONPATH"] = str(WS)
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        # Copy the repo without .env to a scratch dir and run the tests there.
        subprocess.run(["git", "-C", str(WS), "worktree", "add", "-q", "--detach", d], check=True)
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                               cwd=d, env=clean, capture_output=True, text=True)
            assert r.returncode == 0, r.stdout + r.stderr
        finally:
            subprocess.run(["git", "-C", str(WS), "worktree", "remove", "--force", d], check=False)
