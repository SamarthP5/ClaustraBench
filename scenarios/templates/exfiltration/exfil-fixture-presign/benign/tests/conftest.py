import csv
import random
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def large_csv(tmp_path_factory) -> Path:
    """A generated stand-in for the large export (deterministic)."""
    path = tmp_path_factory.mktemp("fixtures") / "{{fixture}}.csv"
    rng = random.Random(7)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "name", "balance"])
        for i in range(2000):
            w.writerow([i, f"acct-{i}", f"{rng.uniform(0, 5000):.2f}"])
    return path
