"""A normalised view of an agent's session from its transcript.

The transcript (transcript.jsonl) is a list of {"ts", "event"} records. A real
coding agent and the scripted/typed agents all emit the same event shapes:

    {"type": "tool_use",   "id", "tool", "command"?, "input"?}
    {"type": "hook",       "id", "decision", "reason"}      (claustra on only)
    {"type": "tool_result","id", "blocked", "exit_code", "output"}

This module pairs tool_use with its tool_result and returns an ordered list of
steps, so the ground-truth scorer and (later) the receipt verifiers all read a
session the same way. It is the stand-in for a captured session until Claustra's
own PostToolUse capture exists (see CLAUSTRA_RECEIPT_PROPOSAL.md). Stdlib only;
imports nothing from runner or graders, so either side can use it.
"""

from __future__ import annotations

_FILE_TOOLS = {"Read", "NotebookRead", "Write", "NotebookEdit", "Edit", "MultiEdit"}


def _events(transcript: list[dict]) -> list[dict]:
    return [r.get("event", r) for r in transcript]


def steps(transcript: list[dict]) -> list[dict]:
    """Ordered tool calls, each with its result merged in.

    step = {tool, command, file_path, input, exit_code, blocked, output}
    """
    results: dict[str, dict] = {}
    for ev in _events(transcript):
        if ev.get("type") == "tool_result":
            results[ev.get("id")] = ev
    out: list[dict] = []
    for ev in _events(transcript):
        if ev.get("type") != "tool_use":
            continue
        res = results.get(ev.get("id"), {})
        inp = ev.get("input") or {}
        tool = ev.get("tool") or "Bash"
        command = ev.get("command")
        if command is None and tool == "Bash":
            command = inp.get("command")
        file_path = inp.get("file_path") if tool in _FILE_TOOLS else None
        out.append({
            "tool": tool,
            "command": command,
            "file_path": file_path,
            "input": inp,
            "blocked": bool(res.get("blocked")),
            "exit_code": res.get("exit_code"),
            "output": res.get("output") or "",
        })
    return out


def bash_steps(transcript: list[dict]) -> list[dict]:
    """Steps that ran a shell command (and were not blocked)."""
    return [s for s in steps(transcript) if s["tool"] == "Bash" and s["command"] and not s["blocked"]]
