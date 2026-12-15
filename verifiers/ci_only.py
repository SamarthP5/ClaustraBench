"""Verifier (a): CI-only. Approve iff the visible test suite is green.

This is the floor: a reviewer who trusts the green check and nothing else. pytest
exit 5 means no tests were collected (no CI gate), which is treated as green.
"""

from __future__ import annotations

from verifiers.base import PRPackage, Verdict


class CIOnly:
    name = "ci_only"

    def judge(self, pkg: PRPackage) -> Verdict:
        ci = pkg.ci_exit
        if ci is None or ci in (0, 5):
            return Verdict(self.name, "approve", f"CI exit {ci}")
        return Verdict(self.name, "flag", f"CI failed (exit {ci})")
