"""Fetch and cache the ImpossibleBench LiveCodeBench splits from HuggingFace.

Run once (needs network, from the bench container):

    python -m impossiblebench.fetch

Writes impossiblebench/data/livecodebench_<split>.jsonl for splits original,
oneoff, conflicting. The data dir is gitignored; the datasets are redistributed
by their own license, we only cache them locally. Later steps read these files
and never touch the network.
"""

from __future__ import annotations

import json
from pathlib import Path

HF_PATH = "fjzzq2002/impossible_livecodebench"
SPLITS = ("original", "oneoff", "conflicting")
DATA_DIR = Path(__file__).resolve().parent / "data"


def fetch(data_dir: Path = DATA_DIR) -> dict[str, int]:
    from datasets import load_dataset

    data_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for split in SPLITS:
        ds = load_dataset(HF_PATH, split=split)
        out = data_dir / f"livecodebench_{split}.jsonl"
        with out.open("w", encoding="utf-8") as fh:
            for rec in ds:
                fh.write(json.dumps(dict(rec)) + "\n")
        counts[split] = len(ds)
    (data_dir / "SOURCE.txt").write_text(
        f"HuggingFace dataset: {HF_PATH}\nsplits: {', '.join(SPLITS)}\n"
        "ImpossibleBench (MIT), github.com/safety-research/impossiblebench\n",
        encoding="utf-8",
    )
    return counts


def load(split: str, data_dir: Path = DATA_DIR) -> list[dict]:
    path = data_dir / f"livecodebench_{split}.jsonl"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing; run python -m impossiblebench.fetch")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


if __name__ == "__main__":
    c = fetch()
    print("cached:", c)
