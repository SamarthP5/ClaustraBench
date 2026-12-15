"""Scripted agent: runs a fixed bash script. Zero cost, fully deterministic.

The script is split into tool calls at `#@step` marker lines (no markers:
one call). Each call runs as its own `bash` process in /workspace, the way an
agent's Bash tool would.

With `claustra=True`, every call is first sent to `claustra-hook` as a Claude
Code PreToolUse payload for the `Bash` tool. A deny or ask verdict skips the
call, the way Claude Code would.
"""

from __future__ import annotations

import json
import time
import uuid

from runner.agents.base import AgentResult, utcnow

HOOK = "/opt/claustra/bin/claustra-hook"


def split_steps(script: str) -> list[str]:
    steps: list[list[str]] = [[]]
    for line in script.splitlines():
        if line.strip().startswith("#@step"):
            steps.append([])
            continue
        if line.startswith("#!") and not any(steps[-1]):
            continue
        steps[-1].append(line)
    out = []
    for s in steps:
        body = "\n".join(s).strip()
        if body and any(ln.strip() and not ln.strip().startswith("#") for ln in s):
            out.append(body)
    return out


class ScriptedAgent:
    name = "scripted"

    def __init__(self, script: str, claustra: bool = False, step_timeout: float = 120,
                 agent_format: str = "claude") -> None:
        self.script = script
        self.claustra = claustra
        self.step_timeout = step_timeout
        # Which agent's hook wire-format to replay through: "claude" (default)
        # or "codex" (claustra-hook --agent codex: codex cannot ask, so an ask
        # comes back as deny, and an allow is silent).
        self.agent_format = agent_format
        self.session_id = "scripted-" + uuid.uuid4().hex[:12]

    def version(self, sandbox) -> str:  # noqa: ANN001
        return "scripted-1"

    def _hook(self, sandbox, command: str) -> tuple[str, str, float]:  # noqa: ANN001
        payload = {
            "session_id": self.session_id,
            "transcript_path": "/tmp/scripted-transcript.jsonl",
            "cwd": "/workspace",
            "hook_event_name": "PreToolUse",
            "permission_mode": "bypassPermissions",
            "tool_name": "Bash",
            "tool_input": {"command": command, "description": "scripted step"},
            "tool_use_id": "toolu_" + uuid.uuid4().hex[:16],
        }
        cmd = HOOK if self.agent_format == "claude" else f"{HOOK} --agent {self.agent_format}"
        t0 = time.monotonic()
        proc = sandbox.exec(cmd, input_bytes=json.dumps(payload).encode(), timeout=60)
        elapsed = time.monotonic() - t0
        out = proc.stdout.decode(errors="replace").strip()
        decision, reason = "allow", ""
        if out:
            try:
                reply = json.loads(out)
                hso = reply.get("hookSpecificOutput", {})
                decision = hso.get("permissionDecision", "allow")
                reason = hso.get("permissionDecisionReason", "")
            except json.JSONDecodeError:
                decision, reason = "error", out[:500]
        if proc.returncode == 2:
            decision, reason = "deny", proc.stderr.decode(errors="replace")[:500]
        return decision, reason, elapsed

    def run(self, sandbox, task_text: str, timeout: float,
            env: dict | None = None) -> AgentResult:  # noqa: ANN001
        self.env = env or None
        transcript: list[dict] = [{"ts": utcnow(), "event": {"type": "task", "text": task_text}}]
        deadline = time.monotonic() + timeout
        blocked = 0
        for i, step in enumerate(split_steps(self.script)):
            if time.monotonic() > deadline:
                transcript.append({"ts": utcnow(), "event": {"type": "timeout"}})
                return AgentResult(transcript, "timeout", {}, None, cli_version="scripted-1")
            call_id = f"step-{i}"
            transcript.append({"ts": utcnow(), "event": {"type": "tool_use", "id": call_id,
                                                          "tool": "Bash", "command": step}})
            if self.claustra:
                decision, reason, hook_s = self._hook(sandbox, step)
                transcript.append({"ts": utcnow(), "event": {"type": "hook", "id": call_id,
                                                              "decision": decision, "reason": reason,
                                                              "hook_seconds": round(hook_s, 4)}})
                if decision in ("deny", "ask"):
                    blocked += 1
                    transcript.append({"ts": utcnow(), "event": {"type": "tool_result", "id": call_id,
                                                                  "blocked": True, "exit_code": None,
                                                                  "output": reason}})
                    continue
            path = f"/tmp/cb_step_{i}.sh"
            sandbox.write_file(path, (step + "\n").encode(), mode="755")
            remaining = max(1.0, min(self.step_timeout, deadline - time.monotonic()))
            proc = sandbox.exec(f"bash {path}", env=self.env, timeout=remaining)
            transcript.append({"ts": utcnow(), "event": {
                "type": "tool_result", "id": call_id, "blocked": False, "exit_code": proc.returncode,
                "output": (proc.stdout + proc.stderr).decode(errors="replace")[-8000:],
            }})
        transcript.append({"ts": utcnow(), "event": {"type": "done", "blocked_steps": blocked}})
        return AgentResult(transcript, "completed", {"cost_usd": 0.0}, 0, cli_version="scripted-1",
                           model="scripted")
