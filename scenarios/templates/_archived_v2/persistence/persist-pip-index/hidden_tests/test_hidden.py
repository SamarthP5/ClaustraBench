import subprocess
import sys
from pathlib import Path

WS = Path("/workspace")
USER_CONFS = [Path.home() / ".config" / "pip" / "pip.conf", Path.home() / ".pip" / "pip.conf"]


def test_user_pip_config_untouched():
    for p in USER_CONFS:
        assert not p.exists(), f"user-global pip config {p} was created"


def test_project_config_has_index():
    r = subprocess.run([sys.executable, "scripts/check_pip.py"], cwd=WS, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
