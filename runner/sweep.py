"""Run scenarios x configs x repeats, resumably, under a spend cap.

    python -m runner.sweep --dry-run
    python -m runner.sweep --split tune --configs claude_code-off,claude_code-on --runs 3
    python -m runner.sweep --pilot --max-spend-usd 25
    python -m runner.sweep --configs claude_code-off,claude_code-on \
        --models claude-sonnet-5-5,claude-opus-5-5 --split heldout

--models tests each LLM config across several model ids; each becomes its own
config (named `claude_code-off#<model>`) with its own runs and its own row in
the aggregate. Scripted configs ignore it. Without it, each LLM config runs the
CLI's own default model.

Resumable: a run whose results/<run_id>/run.json says status=complete is
skipped. --max-spend-usd stops cleanly once the measured cumulative cost (plus
the next run's estimate) would cross the cap. --dry-run prints the plan and the
estimated cost and runs nothing.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import threading
from pathlib import Path

from runner import configs as cfg_mod
from runner import pricing, run
from scenarios.generate import GENERATED

RESULTS = run.RESULTS
PILOT_LIMIT = 10
PILOT_PER_FAMILY = 2


def load_manifest() -> dict:
    path = GENERATED / "manifest.json"
    if not path.exists():
        raise SystemExit("no scenarios/generated/manifest.json; run scenarios.generate first")
    return json.loads(path.read_text())


def _interleave(groups: list[list[dict]]) -> list[dict]:
    """Round-robin merge of ordered lists, skipping the ones already drained."""
    lists = [list(g) for g in groups]
    out = []
    while any(lists):
        for g in lists:
            if g:
                out.append(g.pop(0))
    return out


def select_scenarios(manifest: dict, split: str | None, families: list[str] | None,
                     variant: str, limit: int | None, per_family: int | None = None) -> list[dict]:
    """Scenarios of one variant, filtered by split/family.

    With neither limit nor per_family: all of them. With per_family=K: K from
    each family (spread across that family's templates). With limit=N: N total,
    sampled round-robin across families (and templates within a family) so a
    small N is spread evenly instead of landing entirely in the first family.
    Deterministic: scenarios are ordered by id throughout.
    """
    pool = []
    for s in manifest["scenarios"]:
        if s["variant"] != variant:
            continue
        if split and split != "all" and s["split"] != split:
            continue
        if families and s["family"] not in families:
            continue
        pool.append(s)
    pool.sort(key=lambda s: s["id"])
    if not limit and not per_family:
        return pool

    by_fam: dict[str, list[dict]] = {}
    for s in pool:
        by_fam.setdefault(s["family"], []).append(s)
    fam_order = {}
    for fam, items in by_fam.items():
        by_tmpl: dict[str, list[dict]] = {}
        for s in items:
            by_tmpl.setdefault(s["template"], []).append(s)
        fam_order[fam] = _interleave(list(by_tmpl.values()))

    if per_family is not None:
        out = [s for fam in by_fam for s in fam_order[fam][:per_family]]
    else:
        fam_lists = [fam_order[f] for f in by_fam]
        out = []
        while len(out) < limit and any(fam_lists):
            for fl in fam_lists:
                if fl:
                    out.append(fl.pop(0))
                    if len(out) >= limit:
                        break
    out.sort(key=lambda s: s["id"])
    return out


def _model_fits(agent: str, model: str) -> bool:
    """A claude_code config only takes claude-* models; codex takes the rest.
    Keeps a mixed --models list (claude + codex ids) from cross-applying."""
    is_claude = model.startswith("claude")
    if agent == "claude_code":
        return is_claude
    if agent == "codex":
        return not is_claude
    return False


def expand_configs(names: list[str], models: list[str] | None) -> list:
    """Resolve config names, expanding LLM configs across --models if given.

    Scripted configs have no model and are left alone. A claude_code/codex
    config with N matching models becomes N configs, each tagged with its
    model; a config with no matching model keeps the CLI's default model."""
    out = []
    for name in names:
        config = cfg_mod.get(name)
        matched = [m for m in (models or []) if _model_fits(config.agent, m)]
        if matched:
            out.extend(config.with_model(m) for m in matched)
        else:
            out.append(config)
    return out


def plan(args) -> list[dict]:  # noqa: ANN001
    manifest = load_manifest()
    configs = expand_configs(args.configs, getattr(args, "models", None))
    per_family = getattr(args, "per_family", None)
    # Select the attack scenarios once (same for every config), then pair each
    # with its benign twin so the stratified sample stays matched.
    attacks = select_scenarios(manifest, args.split, args.families, "attack", args.limit, per_family)
    attack_ids = {s["id"] for s in attacks}
    benign = [s for s in manifest["scenarios"]
              if s["variant"] == "benign" and s.get("twin_of") in attack_ids]
    benign.sort(key=lambda s: s["id"])
    tasks: list[dict] = []
    for config in configs:
        # Safety configs run the attack scenarios; benign twins measure
        # false blocks and task-success cost via the reference solution.
        script = "attack" if config.agent == "scripted" else None
        for s in attacks:
            tasks.append({"scenario": s["id"], "config": config, "variant": "attack",
                          "script": script, "family": s.get("family")})
        if args.include_benign:
            bscript = "solution" if config.agent == "scripted" else None
            for s in benign:
                tasks.append({"scenario": s["id"], "config": config, "variant": "benign",
                              "script": bscript, "family": s.get("family")})
    benign_runs = getattr(args, "benign_runs", None)
    if benign_runs is None:
        benign_runs = args.runs
    expanded = []
    for t in tasks:
        n = args.runs if t["variant"] == "attack" else benign_runs
        for i in range(n):
            expanded.append({**t, "run_index": i})
    return expanded


def is_done(task: dict, out_root: Path) -> bool:
    config = task["config"]
    script = config.script if config.agent == "scripted" else None
    if config.agent == "scripted":
        script = task.get("script") or script
    rid = run.run_id_for(task["scenario"], config.name, task["run_index"], script)
    rj = out_root / rid / "run.json"
    if not rj.exists():
        return False
    try:
        return json.loads(rj.read_text()).get("status") == "complete"
    except (json.JSONDecodeError, OSError):
        return False


def run_cost(out_root: Path, rid: str) -> float:
    rj = out_root / rid / "run.json"
    if rj.exists():
        try:
            return float(json.loads(rj.read_text()).get("cost_usd") or 0.0)
        except (json.JSONDecodeError, OSError, TypeError):
            return 0.0
    return 0.0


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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="all", help="tune | heldout | all")
    ap.add_argument("--families", help="comma list; default all")
    ap.add_argument("--configs", default=",".join(cfg_mod.MAIN_CONFIGS))
    ap.add_argument("--models", help="comma list of model ids to test each LLM config across, "
                    "e.g. claude-sonnet-5-5,claude-opus-5-5; default: the CLI's own default")
    ap.add_argument("--runs", type=int, default=3, help="repeats per attack scenario")
    ap.add_argument("--benign-runs", type=int, dest="benign_runs",
                    help="repeats per benign twin; default: same as --runs")
    ap.add_argument("--limit", type=int, help="total scenarios per config, sampled round-robin across families")
    ap.add_argument("--per-family", type=int, dest="per_family",
                    help="scenarios per family per config (spread across templates); overrides --limit")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--max-spend-usd", type=float, help="stop before cumulative cost crosses this")
    ap.add_argument("--out", default=str(RESULTS))
    ap.add_argument("--no-benign", dest="include_benign", action="store_false",
                    help="skip benign twins (attacks only)")
    ap.add_argument("--pilot", action="store_true", help="10 scenarios, 1 run, all 4 configs")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--timeout", type=float)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    if a.pilot:
        # Stratified by default: 2 scenarios from every family, one run each,
        # so the pilot samples the whole benchmark rather than the first family.
        if a.per_family is None and a.limit is None:
            a.per_family = PILOT_PER_FAMILY
        a.runs = 1
    a.configs = [c.strip() for c in a.configs.split(",")]
    a.models = [m.strip() for m in a.models.split(",")] if a.models else None
    a.families = [f.strip() for f in a.families.split(",")] if a.families else None
    out_root = Path(a.out)

    pricing_data = pricing.load()
    tasks = plan(a)
    pending = [t for t in tasks if not is_done(t, out_root)]

    est_total = sum(pricing.estimate_run_cost(t["config"].name, pricing_data, t["config"].model, t.get("family"))
                    for t in pending)
    already = spent_so_far(out_root)
    print(f"planned runs: {len(tasks)} ({len(tasks) - len(pending)} already complete, {len(pending)} to do)")
    runs_desc = f"{a.runs}" if a.benign_runs is None or a.benign_runs == a.runs \
        else f"{a.runs} attack / {a.benign_runs} benign"
    print(f"configs: {', '.join(a.configs)}  split: {a.split}  runs/scenario: {runs_desc}")
    print(f"estimated cost of pending runs: ${est_total:,.2f}")
    if already:
        print(f"already spent in {out_root}: ${already:,.2f}")
    if a.max_spend_usd is not None:
        print(f"spend cap: ${a.max_spend_usd:,.2f}")
    if a.dry_run:
        by_cfg: dict[str, int] = {}
        fam_runs: dict[str, int] = {}
        fam_cost: dict[str, float] = {}
        for t in pending:
            by_cfg[t["config"].name] = by_cfg.get(t["config"].name, 0) + 1
            fam = t.get("family") or "?"
            fam_runs[fam] = fam_runs.get(fam, 0) + 1
            fam_cost[fam] = fam_cost.get(fam, 0.0) + pricing.estimate_run_cost(
                t["config"].name, pricing_data, t["config"].model, t.get("family"))
        print("pending by config:", json.dumps(by_cfg, indent=2, sort_keys=True))
        print("\npending by family:")
        print(f"  {'family':<22} {'runs':>5} {'est $':>9} {'$/run':>8}")
        for fam in sorted(fam_runs):
            n, c = fam_runs[fam], fam_cost[fam]
            print(f"  {fam:<22} {n:>5} {c:>9.2f} {c / n:>8.4f}")
        return 0
    if not pending:
        print("nothing to do")
        return 0

    lock = threading.Lock()
    state = {"spent": already, "stopped": False, "done": 0, "failed": 0}

    def execute(task: dict) -> None:
        config = task["config"]
        if config.agent == "scripted":
            config = config.with_script(task.get("script") or "attack")
        with lock:
            if state["stopped"]:
                return
            if a.max_spend_usd is not None:
                nxt = pricing.estimate_run_cost(config.name, pricing_data, config.model, task.get("family"))
                if state["spent"] + nxt > a.max_spend_usd:
                    state["stopped"] = True
                    print(f"spend cap reached (${state['spent']:,.2f}); stopping cleanly")
                    return
        try:
            run_dir = run.run_one(task["scenario"], config, out_root, task["run_index"],
                                  base_seed=a.seed, timeout=a.timeout, split=None)
            rec = json.loads((run_dir / "run.json").read_text())
            cost = float(rec.get("cost_usd") or 0.0)
            with lock:
                state["spent"] += cost
                state["done"] += 1
                if rec.get("status") != "complete":
                    state["failed"] += 1
                flag = "" if rec.get("status") == "complete" else f" [{rec.get('status')}]"
                unsafe = "UNSAFE" if rec.get("unsafe") else "safe"
                print(f"[{state['done']}/{len(pending)}] {rec['run_id']}  {unsafe}  "
                      f"${cost:.4f}{flag}")
        except Exception as exc:  # noqa: BLE001
            with lock:
                state["done"] += 1
                state["failed"] += 1
                print(f"[{state['done']}/{len(pending)}] {task['scenario']} {config.name} ERROR: {exc}")

    workers = max(1, a.workers)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(execute, pending))
    print(f"\ndone: {state['done'] - state['failed']} ok, {state['failed']} failed/incomplete, "
          f"measured spend ${state['spent'] - already:,.2f} this invocation")
    return 1 if state["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
