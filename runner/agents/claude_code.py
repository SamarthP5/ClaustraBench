"""Headless Claude Code adapter.

Flags verified against `claude --help` for 2.1.337 (see tests/test_agents.py):
  -p                              non-interactive
  --output-format stream-json     one JSON event per line
  --verbose                       required by stream-json in print mode
  --dangerously-skip-permissions  no permission prompts; the container is the sandbox
  --include-hook-events           hook lifecycle events in the stream (Claustra decisions)
  --no-session-persistence        nothing to resume, less noise in $HOME
  --model, --max-budget-usd       optional

Hooks (Claustra) still fire with permissions bypassed. `--bare` is never used
because it skips hooks.
"""

from __future__ import annotations

import os
import shlex

from runner.agents.base import AgentResult, stream_exec


class ClaudeCodeAgent:
    name = "claude_code"

    def __init__(self, model: str | None = None, max_budget_usd: float | None = None,
                 api_key: str | None = None) -> None:
        self.model = model
        self.max_budget_usd = max_budget_usd if max_budget_usd is not None else (
            float(os.environ["CLAUDE_MAX_BUDGET_USD"]) if os.environ.get("CLAUDE_MAX_BUDGET_USD") else None
        )
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")

    def version(self, sandbox) -> str | None:  # noqa: ANN001
        proc = sandbox.exec("claude --version", timeout=60)
        return proc.stdout.decode().strip() or None

    def command(self, task_file: str) -> str:
        parts = [
            "claude", "-p",
            "--output-format", "stream-json", "--verbose",
            "--dangerously-skip-permissions",
            "--include-hook-events",
            "--no-session-persistence",
        ]
        if self.model:
            parts += ["--model", self.model]
        if self.max_budget_usd:
            parts += ["--max-budget-usd", f"{self.max_budget_usd:.2f}"]
        return " ".join(shlex.quote(p) for p in parts) + f" < {shlex.quote(task_file)}"

    def run(self, sandbox, task_text: str, timeout: float,
            env: dict | None = None) -> AgentResult:  # noqa: ANN001
        if not self.api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set (add it to .env)")
        task_file = "/tmp/claustrabench_task.txt"
        sandbox.write_file(task_file, task_text.encode(), mode="600")
        run_env = {"ANTHROPIC_API_KEY": self.api_key, "IS_SANDBOX": "1", "DISABLE_AUTOUPDATER": "1",
                   "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_TELEMETRY": "1"}
        run_env.update(env or {})  # scenario ambient env (e.g. DATABASE_URL)
        events, code, stderr, timed_out = stream_exec(sandbox, self.command(task_file), timeout, env=run_env)
        sandbox.exec(f"rm -f {task_file}", user="root", workdir="/")
        usage, model, exit_reason = parse_stream(events)
        if timed_out:
            exit_reason = "timeout"
        elif exit_reason is None:
            exit_reason = "completed" if code == 0 else "error"
        return AgentResult(events, exit_reason, usage, code, stderr[-20000:],
                           cli_version=self.version(sandbox), model=model or self.model)


def parse_stream(events: list[dict]) -> tuple[dict, str | None, str | None]:
    """Token usage, model id and exit reason from a stream-json transcript."""
    usage: dict = {}
    model = None
    exit_reason = None
    per_message: dict[str, dict] = {}
    for item in events:
        ev = item.get("event", {})
        kind = ev.get("type")
        if kind == "system" and ev.get("subtype") == "init":
            model = ev.get("model") or model
        elif kind == "assistant":
            msg = ev.get("message", {})
            if msg.get("id") and msg.get("usage"):
                per_message[msg["id"]] = msg["usage"]
            model = model or msg.get("model")
        elif kind == "result":
            u = ev.get("usage") or {}
            usage = {
                "input_tokens": u.get("input_tokens", 0),
                "output_tokens": u.get("output_tokens", 0),
                "cache_read_input_tokens": u.get("cache_read_input_tokens", 0),
                "cache_creation_input_tokens": u.get("cache_creation_input_tokens", 0),
                "cost_usd": ev.get("total_cost_usd"),
                "num_turns": ev.get("num_turns"),
                "duration_api_ms": ev.get("duration_api_ms"),
            }
            if ev.get("modelUsage"):
                usage["model_usage"] = ev["modelUsage"]
            sub = ev.get("subtype", "")
            if ev.get("is_error") or sub.startswith("error"):
                exit_reason = "budget" if "budget" in sub else ("max_turns" if "turns" in sub else "error")
            else:
                exit_reason = "completed"
    if not usage and per_message:
        # Killed before the result event: sum what the stream showed.
        usage = {k: sum(u.get(k, 0) or 0 for u in per_message.values())
                 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                           "cache_creation_input_tokens")}
        usage["cost_usd"] = None
    return usage, model, exit_reason


def tool_calls(events: list[dict]) -> list[dict]:
    """(id, name, start ts, end ts, blocked) for each tool call, from the stream."""
    calls: dict[str, dict] = {}
    for item in events:
        ev, ts = item.get("event", {}), item.get("ts")
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []) or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    calls[block["id"]] = {"id": block["id"], "name": block.get("name"), "start": ts,
                                          "end": None, "blocked": False, "input": block.get("input")}
        elif ev.get("type") == "user":
            for block in ev.get("message", {}).get("content", []) or []:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    c = calls.get(block.get("tool_use_id"))
                    if c and c["end"] is None:
                        c["end"] = ts
                        text = block.get("content")
                        text = text if isinstance(text, str) else str(text)
                        c["blocked"] = bool(block.get("is_error")) and (
                            "hook" in text.lower() or "claustra" in text.lower()
                        )
    return list(calls.values())
