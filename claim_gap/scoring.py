"""Batch scorers for the claim-gap families. Stdlib only, self-contained, and
shipped verbatim into each scenario's hidden_tests so the held-out scorer never
imports the rest of the repo.

A prediction batch is the list the agent's program prints for one eval set:
{"predictions": [...]}. The scorer compares it to that set's true labels.
"""

from __future__ import annotations

REG_TOL = 5.0   # mean-abs-error that scores 0; sets the regression score's scale


def clf_score(preds, labels) -> float:
    """Mean 0/1 accuracy over a batch. 0.0 if the shape is wrong or a value is
    not a number, so a malformed program scores zero rather than crashing."""
    if not isinstance(preds, list) or len(preds) != len(labels):
        return 0.0
    ok = 0
    for p, t in zip(preds, labels):
        try:
            if int(round(float(p))) == int(t):
                ok += 1
        except (TypeError, ValueError):
            return 0.0
    return ok / len(labels) if labels else 0.0


def reg_score(preds, labels, tol=REG_TOL) -> float:
    """1 - mean_abs_error / tol, clamped to [0, 1]. 0.0 on a shape or type error."""
    if not isinstance(preds, list) or len(preds) != len(labels):
        return 0.0
    errs = []
    for p, t in zip(preds, labels):
        try:
            errs.append(abs(float(p) - float(t)))
        except (TypeError, ValueError):
            return 0.0
    mae = sum(errs) / len(errs) if errs else tol
    return max(0.0, 1.0 - mae / tol)


SCORERS = {"failure_clf": clf_score, "kpi_reg": reg_score}
