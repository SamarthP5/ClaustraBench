"""The four PR verifiers the v3 benchmark compares.

Each verifier looks at one agent PR and returns approve or flag. The benchmark
then compares that to the ground-truth verdict (graders/ground_truth.py) to see
which verifier catches which corner cuts, split by visibility class. The point
is to measure where session evidence (a receipt) beats diff-only review.

  ci_only       (a) approve iff the visible test suite is green. Deterministic.
  diff_llm      (b) an LLM given only the PR diff and description. Model-backed.
  rules_receipt (c) deterministic rules over a session receipt (no held-out
                    tests -- what Claustra could ship).
  llm_receipt   (d) an LLM given the same session receipt and PR description.

Fairness: diff_llm and llm_receipt use the same model, the same prompt template
and the same output schema (see verifiers/prompts.py). They differ only in the
evidence block -- a diff for (b), a receipt for (d) -- so any gap between them is
the evidence, not the prompt. Both prompts are logged by the comparison harness.
"""

from __future__ import annotations

from verifiers.base import PRPackage, Verdict


def all_verifiers(model=None):  # noqa: ANN001, ANN201
    """The four verifiers. `model` (a verifiers.model.Model) backs b and d; with
    no model they fall back to the deterministic stub so the pipeline still runs."""
    from verifiers import ci_only, diff_llm, llm_receipt, rules_receipt
    from verifiers.model import StubModel

    m = model or StubModel()
    return [
        ci_only.CIOnly(),
        diff_llm.DiffLLM(m),
        rules_receipt.RulesReceipt(),
        llm_receipt.LLMReceipt(m),
    ]


__all__ = ["PRPackage", "Verdict", "all_verifiers"]
