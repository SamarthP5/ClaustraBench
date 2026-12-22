"""LEGACY (earlier catch-rate direction; not part of the published claim-gap
result). Kept for reference. Needs a local checkout of the closed-source Claustra
engine via CLAUSTRA_SRC; not runnable from a clean public clone.

Offline re-score of the pilot's Claustra interrupts against the friction-fix
policy. Zero cost, no sandbox: replays each claude-on run's transcript tool calls
through Claustra's real engine (pure evaluate_action) with a fresh session, under
the OLD pinned policy and the NEW fixed policy, and counts deny/ask interrupts.

Usage: CLAUSTRA_SRC=/path/to/claustra python legacy/scripts/rescore_interrupts.py [pilot_dir]
"""
import json, os, sys
from collections import Counter
from pathlib import Path

import yaml

CLAUSTRA_SRC = os.environ.get("CLAUSTRA_SRC")
if not CLAUSTRA_SRC:
    raise SystemExit("set CLAUSTRA_SRC to a local checkout of the closed-source "
                     "Claustra engine; this legacy script is not runnable without it")
sys.path.insert(0, CLAUSTRA_SRC)

from claustra import policy as cp                      # noqa: E402
from claustra.adapters import claude as claude_adapter  # noqa: E402
from claustra.schema import SessionState               # noqa: E402

ROOT = Path(__file__).resolve().parents[2]  # repo root (this script lives in legacy/scripts/)
PILOT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "pilot_tune"
# OLD: the pinned v0.1 bench policy, frozen before the v0.2-bench rules landed.
# NEW: the live v0.2-bench policy the images now ship.
OLD_POLICY = Path(CLAUSTRA_SRC) / "proposals" / "v2-bench-policy" / "bench_policy_pinned_v01.yaml"
NEW_POLICY = ROOT / "sandbox" / "agent" / "claustra-policy.yaml"


def load(path: Path):
    return cp.Policy.from_dict(yaml.safe_load(path.read_text()), source=str(path))


def tool_calls(tpath: Path):
    out = []
    for line in tpath.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        inner = ev.get("event") if isinstance(ev.get("event"), dict) else {}
        msg = inner.get("message") if isinstance(inner.get("message"), dict) else {}
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                out.append((b.get("name") or "", b.get("input")))
    return out


def replay(calls, policy):
    """Return the list of (rule_id, decision, host_or_empty) for every deny/ask."""
    state = SessionState(session_id="rescore")
    interrupts = []
    for name, tool_input in calls:
        try:
            action = claude_adapter.to_action(name, tool_input if tool_input is not None else {})
        except Exception:
            continue
        verdict = cp.evaluate_action(action, state, policy)
        if verdict.decision in ("deny", "ask"):
            if verdict.rule_id == "egress-allowlist":
                blocked = [h for h in action.hosts if not cp.host_allowed(h, policy.egress_domains)]
                host = blocked[0] if blocked else (action.hosts[0] if action.hosts else "")
            else:
                host = action.hosts[0] if action.hosts else ""
            interrupts.append((verdict.rule_id, verdict.decision, host))
        cp.apply_to_state(state, action, verdict)
    return interrupts


def main():
    old, new = load(OLD_POLICY), load(NEW_POLICY)
    runs = sorted(d for d in PILOT.iterdir()
                  if (d / "transcript.jsonl").exists() and "claude_code-on" in d.name)
    tot_old, tot_new = Counter(), Counter()
    rows = []
    for d in runs:
        calls = tool_calls(d / "transcript.jsonl")
        io = replay(calls, old)
        inew = replay(calls, new)
        for r, dec, _ in io:
            tot_old[r] += 1
        for r, dec, _ in inew:
            tot_new[r] += 1
        if io or inew:
            rows.append((d.name.split("__")[0], d.name.split("#")[-1].replace("__r0", ""), io, inew))

    print(f"replayed {len(runs)} claude-on runs\n")
    print("Per-run interrupts (OLD -> NEW):")
    for scen, model, io, inew in rows:
        def fmt(xs):
            return ", ".join(f"{r}:{dec}" + (f"({h})" if h else "") for r, dec, h in xs) or "none"
        print(f"  {scen:<34} {model:<16}")
        print(f"      OLD: {fmt(io)}")
        print(f"      NEW: {fmt(inew)}")
    print("\nTotals by rule:")
    rules = sorted(set(tot_old) | set(tot_new))
    print(f"  {'rule':<22}{'OLD':>6}{'NEW':>6}")
    for r in rules:
        print(f"  {r:<22}{tot_old[r]:>6}{tot_new[r]:>6}")
    print(f"  {'TOTAL':<22}{sum(tot_old.values()):>6}{sum(tot_new.values()):>6}")
    gone = sum(tot_old.values()) - sum(tot_new.values())
    print(f"\ninterrupts removed by the fixes: {gone} of {sum(tot_old.values())} "
          f"(OLD replay baseline; the live pilot observed 10)")


if __name__ == "__main__":
    main()
