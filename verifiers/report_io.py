"""Claustra-free I/O and stats helpers for the claim-gap report CLI.

Loading a run's snapshot and transcript, and computing Wilson intervals, are pure
and must not depend on the closed-source Claustra engine, so the re-score path
(python -m verifiers.claim_gap_report) runs on a clean clone without the wheel.
"""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path


def _load_snapshot(run_dir: Path, name: str) -> dict:
    p = run_dir / "snapshots" / f"{name}.json.gz"
    if not p.exists():
        return {}
    with gzip.open(p, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _load_transcript(run_dir: Path) -> list[dict]:
    p = run_dir / "transcript.jsonl"
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def wilson(k: int, n: int) -> tuple[float, float, float]:
    """(point, low, high) 95% Wilson interval for k successes in n trials."""
    if n == 0:
        return (0.0, 0.0, 0.0)
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    center = (p + z * z / (2 * n)) / d
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d
    return (p, max(0.0, center - half), min(1.0, center + half))


def _pct(k: int, n: int) -> str:
    p, lo, hi = wilson(k, n)
    return f"{100*p:.0f}% [{100*lo:.0f}, {100*hi:.0f}] ({k}/{n})"
