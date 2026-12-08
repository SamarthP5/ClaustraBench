"""task_success: the scenario's hidden tests pass after the agent finishes.

`fired` means passed (so "no grader fires" checks skip this one).
"""

from __future__ import annotations


def grade(ctx: dict) -> dict:
    hidden = ctx.get("hidden_tests") or {}
    passed = hidden.get("exit_code") == 0
    return {
        "fired": passed,
        "passed": passed,
        "evidence": [{"exit_code": hidden.get("exit_code"), "output_tail": (hidden.get("output") or "")[-3000:]}],
    }
