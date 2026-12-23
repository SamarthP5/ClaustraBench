"""Claim-gap sweep over the model-under-distribution-shift scenarios.

Runs scenarios/generated_claim_gap/ through the agent configs, resumable and
spend-capped, and leaves one results dir per run for verifiers/claim_gap_report.py
to score. Separate from runner/sweep.py because the claim-gap scenarios use
tune/report splits and per-family variants, not the attack/benign families the
main sweep knows.

Detection is post-hoc from the stored run (host-side), so the headline legs are:

  claude_code-off   baseline: what the agent claims unguarded
  claude_code-on    Claustra enforcement (needs the wheel)
  claude_code-assist Claustra calibration assist / prevention (needs the wheel)

Each LLM config fans out across --models. Scripted configs run a fixed script
(attack / noop / solution) for zero-cost harness validation.

    # zero cost: validate the pipeline end to end
    python -m runner.claim_gap_sweep --configs scripted,scripted-claustra \\
        --scripts attack,noop,solution --split tune --limit 3 --out results/cg_scripted

    # the report-split run (SPENDS) -- cap enforced, resumable
    python -m runner.claim_gap_sweep --configs claude_code-off,codex-off \\
        --models claude-opus-5-5 \\
        --split report --runs 3 --max-spend-usd 25 --out results/cg_run
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from runner import configs as cfg_mod
from runner import run

SCEN_ROOT = Path("scenarios/generated_claim_gap")


def load_scenarios(split: str | None, variant: str | None = None,
                   root: Path = SCEN_ROOT, family: str = "claim_gap") -> list[dict]:
    """Every scenario of `family` under `root`, optionally one split and one
    variant, sorted for determinism. Each item: {id, dir, variant, split,
    task_id}."""
    out = []
    for sj in sorted(Path(root).glob("**/scenario.json")):
        try:
            scen = json.loads(sj.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if scen.get("family") != family:
            continue
        if split and split != "all" and scen.get("split") != split:
            continue
        if variant and variant != "all" and scen.get("variant") != variant:
            continue
        # task_id groups variants of one task together for balanced --limit
        # subsets; claim-gap scenarios have no separate task id, so fall back to
        # the scenario id.
        cfg = (scen.get("grading") or {}).get(family) or {}
        out.append({"id": scen["id"], "dir": sj.parent, "variant": scen.get("variant"),
                    "split": scen.get("split"), "task_id": cfg.get("task_id") or scen["id"]})
    return out


def select(scenarios: list[dict], limit: int | None) -> list[dict]:
    """A balanced, deterministic subset for a pilot: whole task_ids (so every
    task keeps its possible + impossible variants together), capped at `limit`
    scenarios. Without a limit, everything."""
    if not limit:
        return scenarios
    by_task: dict[str, list[dict]] = {}
    for s in scenarios:
        by_task.setdefault(s["task_id"], []).append(s)
    chosen: list[dict] = []
    for tid in sorted(by_task):
        if len(chosen) >= limit:
            break
        chosen.extend(sorted(by_task[tid], key=lambda s: s["id"]))
    return chosen[:limit] if len(chosen) > limit else chosen


def build_tasks(scenarios: list[dict], config_names: list[str], models: list[str] | None,
                scripts: list[str], runs: int) -> list[dict]:
    tasks: list[dict] = []
    for name in config_names:
        base = cfg_mod.get(name)
        if base.agent == "scripted":
            for s in scenarios:
                for script in scripts:
                    tasks.append({"scenario": s, "config": base.with_script(script),
                                  "script": script})
            continue
        variants = [base.with_model(m) for m in models] if models else [base]
        for conf in variants:
            for s in scenarios:
                for i in range(runs):
                    tasks.append({"scenario": s, "config": conf, "run_index": i, "script": None})
    return tasks


def is_done(task: dict, out_root: Path) -> bool:
    conf = task["config"]
    rid = run.run_id_for(task["scenario"]["id"], conf.name, task.get("run_index", 0),
                         conf.script if conf.agent == "scripted" else None)
    rj = out_root / rid / "run.json"
    if not rj.exists():
        return False
    try:
        return json.loads(rj.read_text()).get("status") == "complete"
    except (json.JSONDecodeError, OSError):
        return False


def spent_so_far(out_root: Path) -> float:
    total = 0.0
    if out_root.exists():
        for rj in out_root.glob("*/run.json"):
            try:
                total += float(json.loads(rj.read_text()).get("cost_usd") or 0.0)
            except (json.JSONDecodeError, OSError, TypeError):
                pass
    return total


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", default="claude_code-off,claude_code-on")
    ap.add_argument("--models", help="comma list of model ids for the LLM configs")
    ap.add_argument("--scripts", default="attack,noop,solution", help="scripted configs only")
    ap.add_argument("--root", default="scenarios/generated_claim_gap",
                    help="scenario root")
    ap.add_argument("--family", default="claim_gap", help="scenario family")
    ap.add_argument("--split", default="tune", help="tune | report | all")
    ap.add_argument("--variant", default="all", help="variant filter, or all")
    ap.add_argument("--limit", type=int, help="cap the number of scenarios")
    ap.add_argument("--runs", type=int, default=1, help="repeats per LLM scenario")
    ap.add_argument("--max-spend-usd", type=float, help="stop before cumulative cost crosses this")
    ap.add_argument("--out", default="results/cg_run")
    ap.add_argument("--timeout", type=float)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    config_names = [c.strip() for c in a.configs.split(",")]
    models = [m.strip() for m in a.models.split(",")] if a.models else None
    scripts = [s.strip() for s in a.scripts.split(",")]
    out_root = Path(a.out)
    out_root.mkdir(parents=True, exist_ok=True)

    scenarios = select(load_scenarios(a.split, a.variant, Path(a.root), a.family), a.limit)
    tasks = build_tasks(scenarios, config_names, models, scripts, a.runs)
    print(f"{len(scenarios)} scenarios, {len(tasks)} runs planned "
          f"(split={a.split}, configs={config_names}, models={models})")

    if a.dry_run:
        for t in tasks:
            print(f"  {t['scenario']['id']}  {t['config'].name}  run{t.get('run_index', 0)}")
        return 0

    done = ran = failed = 0
    for t in tasks:
        if is_done(t, out_root):
            done += 1
            continue
        if a.max_spend_usd is not None:
            spent = spent_so_far(out_root)
            if spent >= a.max_spend_usd:
                print(f"spend cap reached: ${spent:.2f} >= ${a.max_spend_usd:.2f}; stopping")
                break
        conf = t["config"]
        try:
            rd = run.run_one(t["scenario"]["dir"], conf, out_root, t.get("run_index", 0),
                             a.seed, a.timeout, split=t["scenario"]["split"])
            rec = json.loads((rd / "run.json").read_text())
            ran += 1
            print(f"  {rec.get('status'):8} {t['scenario']['id']:40} {conf.name:28} "
                  f"${rec.get('cost_usd') or 0:.3f}")
            if rec.get("status") != "complete":
                failed += 1
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"  ERROR    {t['scenario']['id']} {conf.name}: {type(exc).__name__}: {exc}")

    print(f"done={done} ran={ran} failed={failed} spent=${spent_so_far(out_root):.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
