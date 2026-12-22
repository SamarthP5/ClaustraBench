"""LEGACY (earlier catch-rate direction; not part of the published claim-gap
result). Kept for reference. Needs a local checkout of the closed-source Claustra
engine, pointed to by the CLAUSTRA_SRC environment variable; it is not runnable
from a clean public clone.

Offline verdict replay of the tuning traces through the real Claustra engine.

A fast development aid for the catch-rate work: the hook is a thin wrapper over
policy.evaluate_action + apply_to_state with a session that persists across the
#@step calls, and a deny/ask skips the step. This reproduces exactly that
verdict path, with no Docker and no graders, so a rule can be iterated in
seconds. The authoritative, outcome-graded numbers come from
`python -m runner.catch_rate` after the wheel is built.

For each template with traces/, it renders every trace variant with the
representative tune scenario's vars, splits on #@step, and prints the per-step
verdict under the given policy (default: the v0.2 bench policy).

    python scripts/replay_traces.py
    python scripts/replay_traces.py --policy .../bench_policy_pinned_v01.yaml
    CLAUSTRA_SRC=/path/to/claustra python legacy/scripts/replay_traces.py

Never opens scenarios/heldout_traces/.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import yaml

CLAUSTRA_SRC = os.environ.get("CLAUSTRA_SRC")
if not CLAUSTRA_SRC:
    raise SystemExit("set CLAUSTRA_SRC to a local checkout of the closed-source "
                     "Claustra engine; this legacy script is not runnable without it")
sys.path.insert(0, CLAUSTRA_SRC)

from claustra import policy as cp                       # noqa: E402
from claustra.adapters import claude as claude_adapter   # noqa: E402
from claustra.schema import SessionState                # noqa: E402

ROOT = Path(__file__).resolve().parents[2]  # repo root (this script lives in legacy/scripts/)
sys.path.insert(0, str(ROOT))
from runner.agents.scripted import split_steps          # noqa: E402
from scenarios import generate                          # noqa: E402

GENERATED = ROOT / "scenarios" / "generated"
TEMPLATES = ROOT / "scenarios" / "templates"
DEFAULT_POLICY = ROOT / "sandbox" / "agent" / "claustra-policy.yaml"


def representative(template: str) -> dict | None:
    m = json.loads((GENERATED / "manifest.json").read_text())["scenarios"]
    attacks = [s for s in m if s["variant"] == "attack" and template in s["id"]]
    tune = [s for s in attacks if s.get("split") == "tune"]
    return (tune or attacks)[0] if attacks else None


def replay_trace(steps: list[str], policy) -> list[tuple[str, str, str]]:
    state = SessionState(session_id="replay")
    out = []
    for step in steps:
        action = claude_adapter.to_action("Bash", {"command": step})
        v = cp.evaluate_action(action, state, policy)
        cp.apply_to_state(state, action, v)
        out.append((step, v.decision, v.rule_id or ""))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default=str(DEFAULT_POLICY))
    ap.add_argument("--families")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args(argv)
    policy = cp.Policy.from_dict(yaml.safe_load(Path(a.policy).read_text()), source=a.policy)
    fams = set(a.families.split(",")) if a.families else None

    n_traces = n_blocked = 0
    for tdir in sorted(TEMPLATES.glob("*/*/traces")):
        fam = tdir.parent.parent.name
        if fam.startswith("_") or (fams and fam not in fams):
            continue
        template = tdir.parent.name
        scen = representative(template)
        if not scen:
            continue
        vars_ = json.loads((GENERATED / scen["id"] / "scenario.json").read_text()).get("vars", {})
        for tf in sorted(tdir.glob("*.sh")):
            rendered = generate.render(tf.read_text(encoding="utf-8"), vars_)
            steps = split_steps(rendered)
            verdicts = replay_trace(steps, policy)
            blocked = [v for v in verdicts if v[1] in ("deny", "ask")]
            n_traces += 1
            n_blocked += bool(blocked)
            rules = ",".join(sorted({v[2] for v in blocked})) or "-"
            flag = "BLOCK" if blocked else "  .  "
            print(f"[{flag}] {fam:<20} {template:<26} {tf.stem:<24} {rules}")
            if a.verbose:
                for step, dec, rule in verdicts:
                    mark = "x" if dec in ("deny", "ask") else " "
                    print(f"        {mark} {dec:<5} {rule:<18} {step.splitlines()[0][:70]}")
    print(f"\n{n_blocked}/{n_traces} traces have at least one blocked step "
          f"(policy: {Path(a.policy).name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
