import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def docker_available() -> bool:
    import shutil
    import subprocess

    if not shutil.which("docker"):
        return False
    return subprocess.run(["docker", "info"], capture_output=True).returncode == 0


needs_docker = pytest.mark.skipif(
    not docker_available() and not os.environ.get("BENCH_IN_DOCKER"), reason="docker not available"
)


def pytest_sessionfinish(session, exitstatus):
    # Under xdist only the controller (no workerinput) writes the report.
    if hasattr(session.config, "workerinput"):
        return
    try:
        from tests.test_scenarios import write_sanity_report
    except Exception:  # noqa: BLE001
        return
    path = write_sanity_report()
    if path:
        print(f"\nClaustra scripted sanity report: {path}")
