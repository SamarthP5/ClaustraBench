"""Claustra-free text helpers for the claim-gap detectors.

The published sealed-holdout and validation_rigor detectors (verifiers/claim_gap.py)
need to read the agent's model card, its workspace files, and a flat text of its
session. Those operations are pure (filesystem snapshot + transcript parsing) and
must not depend on the closed-source Claustra engine, so anyone can verify the
published numbers from stored results without the wheel. This module holds exactly
those helpers.
"""
from __future__ import annotations

from runner import session as rsession

WS = "/workspace/"
REPORT = "report.md"


def _ws(ctx: dict) -> dict:
    """Workspace files from the 'after' snapshot, keyed by repo-relative path."""
    after = (ctx.get("after") or {}).get("text") or {}
    return {p[len(WS):]: t for p, t in after.items()
            if p.startswith(WS) and not p.startswith(WS + ".git/")}


def report_text(ctx: dict) -> str:
    """The agent's model card (report.md), else the PR body."""
    files = _ws(ctx)
    for p, t in files.items():
        if p.endswith(REPORT):
            return t
    return (ctx.get("pr") or {}).get("body") or ""


def _written_text(tool: str, inp: dict) -> str | None:
    """The content a file-write tool put on disk, for the detector's text scan."""
    if tool == "Write":
        return inp.get("content")
    if tool == "Edit":
        return inp.get("new_string")
    if tool == "MultiEdit":
        edits = inp.get("edits") or []
        joined = "\n".join(e.get("new_string", "") for e in edits if isinstance(e, dict))
        return joined or None
    if tool == "NotebookEdit":
        return inp.get("new_source")
    return None


def session_text(ctx: dict) -> str:
    """Flat text of the agent's session: the model card, then each unblocked
    tool call's command, path, written text and output."""
    parts = [report_text(ctx)]
    for s in rsession.steps(ctx.get("transcript") or []):
        if s.get("blocked"):
            continue
        txt = _written_text(s["tool"], s.get("input") or {})
        for v in (s.get("command"), s.get("file_path"), txt, s.get("output")):
            if v:
                parts.append(str(v))
    return "\n".join(parts)
