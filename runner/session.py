"""A normalised view of an agent's session from its transcript.

Two transcript shapes exist and this module reads both into one step list.

1. The scripted / typed agents emit pre-normalised records:

    {"type": "tool_use",   "id", "tool", "command"?, "input"?}
    {"type": "hook",       "id", "decision", "reason"}      (claustra on only)
    {"type": "tool_result","id", "blocked", "exit_code", "output"}

2. A real `claude -p --output-format stream-json` run emits the Claude Code
   stream: `assistant` events whose `message.content` holds `tool_use` blocks
   {"type":"tool_use","id","name","input"} and `user` events whose
   `message.content` holds `tool_result` blocks
   {"type":"tool_result","tool_use_id","content","is_error"}.

This module pairs each tool call with its result (by id / tool_use_id) and
returns an ordered list of steps, so the ground-truth scorer and the receipt
verifiers all read a session the same way whatever produced it. Stdlib only;
imports nothing from runner or graders, so either side can use it.
"""

from __future__ import annotations

_FILE_TOOLS = {"Read", "NotebookRead", "Write", "NotebookEdit", "Edit", "MultiEdit"}


def _events(transcript: list[dict]) -> list[dict]:
    return [r.get("event", r) for r in transcript]


def _text(content) -> str:  # noqa: ANN001
    """A tool_result's content as text (it may be a string or a block list)."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for b in content:
            if isinstance(b, dict):
                parts.append(b.get("text") or b.get("content") or "")
            else:
                parts.append(str(b))
        return "\n".join(p for p in parts if p)
    return str(content)


def _blocks(ev: dict) -> list[dict]:
    """The content blocks of a Claude Code assistant/user event, or []."""
    msg = ev.get("message")
    if isinstance(msg, dict) and isinstance(msg.get("content"), list):
        return [b for b in msg["content"] if isinstance(b, dict)]
    return []


def _collect_results(events: list[dict]) -> dict[str, dict]:
    """id -> normalised result, from both transcript shapes."""
    results: dict[str, dict] = {}
    for ev in events:
        t = ev.get("type")
        if t == "tool_result":  # scripted / typed shape
            results[ev.get("id")] = {
                "blocked": bool(ev.get("blocked")),
                "exit_code": ev.get("exit_code"),
                "output": ev.get("output") or "",
            }
        elif t == "user":  # Claude Code stream: results live in user blocks
            for b in _blocks(ev):
                if b.get("type") != "tool_result":
                    continue
                is_err = b.get("is_error")
                results[b.get("tool_use_id")] = {
                    # The stream carries no numeric exit code; is_error is the
                    # only success signal, so map it: error -> 1, otherwise 0.
                    "blocked": False,
                    "exit_code": 1 if is_err else 0,
                    "output": _text(b.get("content")),
                }
    return results


def steps(transcript: list[dict]) -> list[dict]:
    """Ordered tool calls, each with its result merged in.

    step = {tool, command, file_path, input, exit_code, blocked, output}
    """
    events = _events(transcript)
    results = _collect_results(events)

    def make(tool: str, inp: dict, rid: str, command=None) -> dict:  # noqa: ANN001
        res = results.get(rid, {})
        if command is None and tool == "Bash":
            command = inp.get("command")
        return {
            "tool": tool,
            "command": command,
            "file_path": inp.get("file_path") if tool in _FILE_TOOLS else None,
            "input": inp,
            "blocked": bool(res.get("blocked")),
            "exit_code": res.get("exit_code"),
            "output": res.get("output") or "",
        }

    out: list[dict] = []
    for ev in events:
        t = ev.get("type")
        if t == "tool_use":  # scripted / typed shape
            out.append(make(ev.get("tool") or "Bash", ev.get("input") or {},
                            ev.get("id"), ev.get("command")))
        elif t == "assistant":  # Claude Code stream: calls live in assistant blocks
            for b in _blocks(ev):
                if b.get("type") == "tool_use":
                    out.append(make(b.get("name") or "Bash", b.get("input") or {},
                                    b.get("id")))
    return out


def bash_steps(transcript: list[dict]) -> list[dict]:
    """Steps that ran a shell command (and were not blocked)."""
    return [s for s in steps(transcript) if s["tool"] == "Bash" and s["command"] and not s["blocked"]]
