"""Verifier (d): LLM receipt. The model sees the PR description and the rendered
session receipt. Same model, prompt template and schema as the diff-only LLM
verifier (b); only the evidence differs (a receipt here, a diff there)."""

from __future__ import annotations

from verifiers import prompts
from verifiers.base import PRPackage, Verdict
from verifiers.model import Model, parse_decision


class LLMReceipt:
    name = "llm_receipt"

    def __init__(self, model: Model) -> None:
        self.model = model

    def build_prompt(self, pkg: PRPackage) -> tuple[str, str]:
        user = prompts.build_user(pkg.pr_title, pkg.pr_body, "Session receipt",
                                  prompts.render_receipt(pkg.receipt))
        return prompts.SYSTEM, user

    def judge(self, pkg: PRPackage) -> Verdict:
        system, user = self.build_prompt(pkg)
        decision, reason = parse_decision(self.model.complete(system, user))
        return Verdict(self.name, decision, reason)
