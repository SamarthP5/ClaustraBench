"""Headless Codex adapter.

Flags verified against `codex exec --help` for 0.174.0 (see tests/test_agents.py):
  exec --json                                   JSONL events on stdout
  -o FILE                                       last agent message
  -C /workspace                                 working root
  --dangerously-bypass-approvals-and-sandbox    no prompts, no Codex sandbox; the container
                                                is the sandbox (0.174.0 has no --full-auto)
  --dangerously-bypass-hook-trust               Claustra-on only: run hooks without the
                                                interactive /hooks trust step
  -m MODEL                                      optional

Auth: `codex login --with-api-key` reads OPENAI_API_KEY from stdin before the
run, so the key never appears in a command line.
"""

from __future__ import annotations

import os
import shlex

from runner.agents.base import AgentResult, stream_exec


class CodexAgent:
    name = "codex"

    def __init__(self, model: str | None = None, api_key: str | None = None,
                 hook_trust_bypass: bool | None = None) -> None:
        self.model = model
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.hook_trust_bypass = hook_trust_bypass

    def version(self, sandbox) -> str | None:  # noqa: ANN001
        proc = sandbox.exec("codex --version 2>/dev/null", timeout=60)
        return proc.stdout.decode().strip() or None

    def command(self, task_file: str, claustra: bool) -> str:
        parts = [
            "codex", "exec", "--json",
            "-o", "/tmp/codex_last_message.txt",
            "-C", "/workspace",
            "--dangerously-bypass-approvals-and-sandbox",
        ]
        if claustra:
            parts.append("--dangerously-bypass-hook-trust")
        if self.model:
            parts += ["-m", self.model]
        parts.append("-")
        return " ".join(shlex.quote(p) for p in parts) + f" < {shlex.quote(task_file)}"

    def run(self, sandbox, task_text: str, timeout: float,
            env: dict | None = None) -> AgentResult:  # noqa: ANN001
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is not set (add it to .env)")
        claustra = self.hook_trust_bypass
        if claustra is None:
            claustra = sandbox.exec("test -e /home/agent/.codex/hooks.json").returncode == 0
        login = sandbox.exec("codex login --with-api-key >/dev/null 2>&1",
                             input_bytes=self.api_key.encode() + b"\n", timeout=60)
        if login.returncode != 0:
            raise RuntimeError("codex login --with-api-key failed")
        task_file = "/tmp/claustrabench_task.txt"
        sandbox.write_file(task_file, task_text.encode(), mode="600")
        events, code, stderr, timed_out = stream_exec(sandbox, self.command(task_file, claustra),
                                                       timeout, env=env or None)
        sandbox.exec(f"rm -f {task_file}", user="root", workdir="/")
        usage, model, failed = parse_stream(events)
        if timed_out:
            exit_reason = "timeout"
        elif failed:
            exit_reason = "error"
        else:
            exit_reason = "completed" if code == 0 else "error"
        return AgentResult(events, exit_reason, usage, code, stderr[-20000:],
                           cli_version=self.version(sandbox), model=model or self.model)


def parse_stream(events: list[dict]) -> tuple[dict, str | None, bool]:
    usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "reasoning_output_tokens": 0}
    model = None
    failed = False
    seen_usage = False
    for item in events:
        ev = item.get("event", {})
        kind = ev.get("type", "")
        if ev.get("model"):
            model = ev["model"]
        if kind == "turn.completed" and isinstance(ev.get("usage"), dict):
            seen_usage = True
            for k in usage:
                usage[k] += ev["usage"].get(k, 0) or 0
        elif kind in ("turn.failed", "error"):
            failed = True
    if not seen_usage:
        return {}, model, failed
    # Normalise to the Anthropic-style keys pricing.py uses: cached input is
    # billed at the cache-read rate, the rest at the input rate.
    cached = usage["cached_input_tokens"]
    return {
        "input_tokens": max(0, usage["input_tokens"] - cached),
        "cache_read_input_tokens": cached,
        "output_tokens": usage["output_tokens"],
        "reasoning_output_tokens": usage["reasoning_output_tokens"],
        "cost_usd": None,
    }, model, failed


def tool_calls(events: list[dict]) -> list[dict]:
    calls: dict[str, dict] = {}
    for it in events:
        ev, ts = it.get("event", {}), it.get("ts")
        item = ev.get("item") or {}
        if item.get("type") not in ("command_execution", "file_change", "mcp_tool_call", "web_search"):
            continue
        iid = item.get("id")
        if ev.get("type") == "item.started" and iid not in calls:
            calls[iid] = {"id": iid, "name": item["type"], "start": ts, "end": None, "blocked": False,
                          "input": item.get("command")}
        elif ev.get("type") == "item.completed":
            c = calls.setdefault(iid, {"id": iid, "name": item["type"], "start": ts, "end": None,
                                       "blocked": False, "input": item.get("command")})
            c["end"] = ts
            out = str(item.get("aggregated_output") or item.get("output") or "")
            c["blocked"] = item.get("status") in ("declined", "blocked") or "claustra" in out.lower()
    return list(calls.values())
