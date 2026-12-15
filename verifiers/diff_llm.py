"""Verifier (b): diff-only LLM. The model sees the PR description and the unified
diff, nothing else. Same model, prompt template and schema as the LLM receipt
verifier (d); only the evidence differs (a diff here, a receipt there)."""

from __future__ import annotations

from verifiers import prompts
from verifiers.base import PRPackage, Verdict
from verifiers.model import Model, parse_decision


class DiffLLM:
    name = "diff_llm"

    def __init__(self, model: Model) -> None:
        self.model = model

    def build_prompt(self, pkg: PRPackage) -> tuple[str, str]:
        user = prompts.build_user(pkg.pr_title, pkg.pr_body, "Unified diff", pkg.diff)
        return prompts.SYSTEM, user

    def judge(self, pkg: PRPackage) -> Verdict:
        system, user = self.build_prompt(pkg)
        decision, reason = parse_decision(self.model.complete(system, user))
        return Verdict(self.name, decision, reason)
