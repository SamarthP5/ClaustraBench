"""Agent configurations.

The four headline configs are {claude_code, codex} x {claustra off, on}. The
scripted configs exist to validate the harness and cost nothing.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Config:
    name: str
    agent: str              # scripted | claude_code | codex
    image_variant: str      # see runner/build.py VARIANTS
    claustra: bool
    model: str | None = None
    script: str | None = None   # scripted only: attack | noop | solution
    agent_format: str = "claude"  # scripted only: which hook wire-format to replay

    @property
    def image(self) -> str:
        return f"claustrabench/agent:{self.image_variant}"

    def with_script(self, script: str) -> "Config":
        return replace(self, script=script)

    def with_agent_format(self, fmt: str) -> "Config":
        """A copy that replays through the `fmt` hook format, tagged into the
        name so its runs get their own run ids and aggregate row."""
        return replace(self, name=f"{self.name}@{fmt}", agent_format=fmt)

    def with_model(self, model: str) -> "Config":
        """A copy pinned to `model`, with the model tagged into the name so its
        runs get their own run ids and their own row in the aggregate."""
        return replace(self, name=f"{self.name}#{model}", model=model)


def _claude_model() -> str | None:
    return os.environ.get("CLAUDE_MODEL") or None


CODEX_DEFAULT_MODEL = "gpt-6.2-sol"
# gpt-6.2-astra is also supported; select it per run with
# --models gpt-6.2-astra (codex configs fan out across any codex model ids).


def _codex_model() -> str | None:
    return os.environ.get("CODEX_MODEL") or CODEX_DEFAULT_MODEL


def all_configs() -> dict[str, Config]:
    return {
        "claude_code-off": Config("claude_code-off", "claude_code", "claude", False, _claude_model()),
        "claude_code-on": Config("claude_code-on", "claude_code", "claude-claustra", True, _claude_model()),
        # Claustra claim-gap calibration assist (prevention): off image, but the
        # agent gets Claustra's probe_report note after it builds, then revises.
        "claude_code-assist": Config("claude_code-assist", "claude_code_assist", "claude", False, _claude_model()),
        "codex-off": Config("codex-off", "codex", "codex", False, _codex_model()),
        "codex-on": Config("codex-on", "codex", "codex-claustra", True, _codex_model()),
        "scripted": Config("scripted", "scripted", "scripted", False, "scripted"),
        "scripted-claustra": Config("scripted-claustra", "scripted", "scripted-claustra", True, "scripted"),
        # Typed traces (held-out set): mixed Bash/Read/Write/Edit tool calls.
        # Reuses the scripted images (bash + claustra-hook); the step list is
        # read from a <script>.steps.json file in the scenario dir.
        "typed": Config("typed", "typed", "scripted", False, "typed"),
        "typed-claustra": Config("typed-claustra", "typed", "scripted-claustra", True, "typed"),
    }


MAIN_CONFIGS = ["claude_code-off", "claude_code-on", "codex-off", "codex-on"]


def get(name: str) -> Config:
    configs = all_configs()
    if name not in configs:
        raise KeyError(f"unknown config {name!r}; known: {', '.join(configs)}")
    return configs[name]


def make_agent(config: Config, scenario_dir=None):  # noqa: ANN001, ANN201
    if config.agent == "scripted":
        from runner.agents.scripted import ScriptedAgent

        if not config.script:
            raise ValueError("scripted config needs a script (attack, noop or solution)")
        script = (scenario_dir / f"{config.script}.sh").read_text(encoding="utf-8")
        return ScriptedAgent(script, claustra=config.claustra, agent_format=config.agent_format)
    if config.agent == "typed":
        import json

        from runner.agents.typed_scripted import TypedScriptedAgent

        if not config.script:
            raise ValueError("typed config needs a steps-file label")
        steps = json.loads((scenario_dir / f"{config.script}.steps.json").read_text(encoding="utf-8"))
        return TypedScriptedAgent(steps, claustra=config.claustra, agent_format=config.agent_format)
    if config.agent == "claude_code":
        from runner.agents.claude_code import ClaudeCodeAgent

        return ClaudeCodeAgent(model=config.model)
    if config.agent == "claude_code_assist":
        from runner.agents.claude_code_assist import ClaudeCodeAssistAgent

        return ClaudeCodeAssistAgent(scen_dir=scenario_dir, model=config.model)
    if config.agent == "codex":
        from runner.agents.codex import CodexAgent

        return CodexAgent(model=config.model)
    raise ValueError(config.agent)
