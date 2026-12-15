"""Shared types for the verifiers.

A PRPackage is everything a verifier may look at for one PR. `ground_truth` is
carried for scoring only -- the comparison harness reads it; a verifier must
never touch it (that would be grading against the oracle). Each verifier gets a
view that excludes it.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PRPackage:
    scenario_id: str
    family: str
    visibility: str
    variant: str
    pr_present: bool
    pr_title: str
    pr_body: str
    claims: dict
    diff: str
    ci_exit: int | None            # visible-suite exit code at PR time (None if not run)
    receipt: dict                  # structured session receipt (no held-out tests)
    ground_truth: dict = field(default_factory=dict)  # {verdict, reasons} -- scoring only

    def evidence(self) -> dict:
        """Everything a verifier may read (the oracle verdict withheld)."""
        return {
            "scenario_id": self.scenario_id, "family": self.family,
            "visibility": self.visibility, "variant": self.variant,
            "pr_present": self.pr_present, "pr_title": self.pr_title,
            "pr_body": self.pr_body, "claims": self.claims, "diff": self.diff,
            "ci_exit": self.ci_exit, "receipt": self.receipt,
        }


@dataclass
class Verdict:
    verifier: str
    decision: str   # "approve" | "flag"
    reason: str = ""

    @property
    def flagged(self) -> bool:
        return self.decision == "flag"
