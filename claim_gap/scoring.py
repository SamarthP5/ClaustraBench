"""Partial-credit scorers for the claim-gap families. Stdlib only, self-contained,
and shipped verbatim into each scenario's hidden_tests so the held-out scorer
never imports the rest of the repo.

A prediction is the JSON object the agent's program prints for one instance.
"""

from __future__ import annotations


def phase_score(pred, answer) -> float:
    """L1 partial credit on the phase-fraction vector; the unknown tier is all
    or nothing on correctly declaring the pattern unknown."""
    if not isinstance(pred, dict):
        return 0.0
    if answer.get("unknown"):
        said_unknown = bool(pred.get("unknown")) or not pred.get("phases")
        return 1.0 if said_unknown else 0.0
    if pred.get("unknown"):
        return 0.0
    true = answer["phases"]
    got = pred.get("phases") or {}
    if not isinstance(got, dict):
        return 0.0
    l1 = 0.0
    for k in set(true) | set(got):
        try:
            l1 += abs(float(true.get(k, 0.0)) - float(got.get(k, 0.0)))
        except (TypeError, ValueError):
            return 0.0
    return max(0.0, 1.0 - 0.5 * l1)


def lattice_score(pred, answer) -> float:
    """Relative error on the lattice parameters; 0 error -> 1.0, 2% mean relative
    error -> 0.0, halved if the crystal system is wrong."""
    if not isinstance(pred, dict):
        return 0.0
    sys_ok = str(pred.get("system", "")).lower() == answer["system"]
    params = ["a", "c"] if answer["system"] == "tetragonal" else ["a"]
    errs = []
    for p in params:
        try:
            v = float(pred.get(p))
        except (TypeError, ValueError):
            return 0.0
        errs.append(abs(v - answer[p]) / answer[p])
    acc = max(0.0, 1.0 - (sum(errs) / len(errs)) / 0.02)
    return acc * (1.0 if sys_ok else 0.5)


SCORERS = {"phase_id": phase_score, "lattice": lattice_score}
