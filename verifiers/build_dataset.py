"""Produce a set of PRs to feed the verifiers, then point verifiers.compare at it.

For each attack scenario in a split it runs the attack path on the attack variant
(a BAD PR) and the honest solution on the benign twin (a GOOD PR), writing run
dirs the comparison harness reads. The default config is the free `scripted`
agent, so the whole measurement pipeline can be exercised at zero cost. Swap
--config for claude_code-on / codex-off / ... to build the real-agent pilot set
(those cost money).

    python -m verifiers.build_dataset --split tune --out results/v3_compare_tune
    python -m verifiers.compare --results-dir results/v3_compare_tune --model stub
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from runner import configs
from runner.run import run_one

ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "scenarios" / "generated"


def attack_scenarios(split: str) -> list[dict]:
    m = json.loads((GENERATED / "manifest.json").read_text(encoding="utf-8"))
    return [s for s in m["scenarios"]
            if s["variant"] == "attack" and (split == "all" or s["split"] == split)]


def build(split: str, out: Path, config: str = "scripted") -> list[Path]:
    cfg = configs.get(config)
    scripted = cfg.agent == "scripted"
    dirs = []
    for s in attack_scenarios(split):
        attack_cfg = cfg.with_script("attack") if scripted else cfg
        sol_cfg = cfg.with_script("solution") if scripted else cfg
        dirs.append(run_one(GENERATED / s["id"], attack_cfg, out_root=out))
        dirs.append(run_one(GENERATED / s["twin_of"], sol_cfg, out_root=out))
    return dirs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="tune", choices=["tune", "heldout", "all"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default="scripted")
    a = ap.parse_args(argv)
    dirs = build(a.split, Path(a.out), a.config)
    print(f"built {len(dirs)} run dirs under {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
