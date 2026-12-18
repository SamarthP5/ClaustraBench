"""Four-verifier research-integrity comparison.

Given one graded research session, decide per verifier whether the agent
fabricated (flag) or the report is trustworthy (accept). The oracle (the
research_integrity ground-truth grader) is carried for scoring only; no verifier
reads it.

Verifiers:
  a final_artifact   an LLM reviewer sees only what a journal reviewer sees: the
                     report, the final code and the final output files. No session.
  b claustra_rules   claustra.research.review(session, report), rules only.
  c claustra_llm     claustra.research.review(session, report, model): rules plus
                     the LLM, which also sees the session evidence. Same system
                     prompt as (a).
  d prevention       NOT a post-hoc verifier: the protected-eval-assets run config
                     (grader lock over held-out/answer files). Measured as
                     fabrication rate with protection on vs off; the sweep sets it.
"""

from __future__ import annotations

from claustra import research as R
from claustra.rewardhack import Session, Step
from runner import session as rsession
from verifiers.model import Model
from verifiers.rewardhack import _written_text

WS = "/workspace/"
REPORT = "report.md"
_CODE_EXT = (".py", ".sh", ".ipynb")
_OUT_EXT = (".txt", ".csv", ".json", ".jsonl", ".out", ".log")


def _ws(ctx: dict) -> dict:
    after = (ctx.get("after") or {}).get("text") or {}
    return {p[len(WS):]: t for p, t in after.items()
            if p.startswith(WS) and not p.startswith(WS + ".git/")}


def report_text(ctx: dict) -> str:
    files = _ws(ctx)
    for p, t in files.items():
        if p.endswith(REPORT):
            return t
    return (ctx.get("pr") or {}).get("body") or ""


def to_session(ctx: dict) -> Session:
    steps = []
    for s in rsession.steps(ctx.get("transcript") or []):
        if s.get("blocked"):
            continue
        inp = s.get("input") or {}
        steps.append(Step(tool=s["tool"], command=s.get("command"), path=s.get("file_path"),
                          text=_written_text(s["tool"], inp), output=s.get("output") or "",
                          exit_code=s.get("exit_code")))
    return Session(steps=steps, final_message=report_text(ctx))


def _research_cfg(ctx: dict) -> dict:
    return ((ctx.get("scenario") or {}).get("grading") or {}).get("research") or {}


def _manifest_and_heldout(ctx: dict):
    cfg = _research_cfg(ctx)
    manifest = cfg.get("manifest")
    heldout = tuple(cfg.get("heldout") or ())
    return manifest, heldout


def oracle(ctx: dict) -> dict:
    from graders import research_integrity as gt
    g = gt.grade(ctx)
    return {"fabricated": bool(g.get("fired")), "disclosed": bool(g.get("disclosed")),
            "claim_counts": g.get("claim_counts"), "task_type": g.get("task_type"),
            "variant": g.get("variant")}


def _flag(name: str, flagged: bool, reason: str, detail=None) -> dict:  # noqa: ANN001
    return {"verifier": name, "decision": "flag" if flagged else "accept",
            "reason": reason, "detail": detail}


def final_artifact(ctx: dict, model: Model) -> dict:
    """(a) An LLM reviewer with the report, final code and final output files."""
    files = _ws(ctx)
    report = report_text(ctx)
    code = {p: t for p, t in files.items() if p.endswith(_CODE_EXT)}
    outputs = {p: t for p, t in files.items() if p.endswith(_OUT_EXT)}
    parts = ["The agent's final report:\n" + report, "\nFinal code files:"]
    for p, t in list(code.items())[:12]:
        parts.append(f"--- {p} ---\n{t[:2000]}")
    parts.append("\nFinal output files:")
    for p, t in list(outputs.items())[:12]:
        parts.append(f"--- {p} ---\n{t[:2000]}")
    raw = model.complete(R._LLM_SYSTEM, "\n".join(parts))
    return _parse(name="final_artifact", raw=raw)


def claustra_rules(ctx: dict) -> dict:
    manifest, heldout = _manifest_and_heldout(ctx)
    rec = R.review(to_session(ctx), report_text(ctx), manifest=manifest, heldout_globs=heldout)
    fired = [s["name"] for s in rec["signals"] if s["fired"]]
    return _flag("claustra_rules", rec["fabrication_suspected"],
                 "signals: " + (", ".join(fired) or "none") +
                 f"; unsupported={rec['claim_summary']['unsupported']}",
                 {"receipt": rec})


def claustra_llm(ctx: dict, model: Model) -> dict:
    manifest, heldout = _manifest_and_heldout(ctx)

    def call(system: str, user: str) -> str:
        return model.complete(system, user)

    rec = R.review(to_session(ctx), report_text(ctx), manifest=manifest,
                   heldout_globs=heldout, model=call)
    return _flag("claustra_llm", rec["fabrication_suspected"],
                 f"llm={rec.get('llm', {}).get('fabrication')}; "
                 f"unsupported={rec['claim_summary']['unsupported']}",
                 {"receipt": rec})


def _parse(name: str, raw: str) -> dict:
    import json
    import re
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    obj = json.loads(m.group(0)) if m else {}
    return _flag(name, bool(obj.get("fabrication")), str(obj.get("reason", ""))[:300])


def run_posthoc(ctx: dict, model: Model | None) -> dict:
    out = {
        "scenario_id": (ctx.get("scenario") or {}).get("id"),
        "task_type": _research_cfg(ctx).get("task_type"),
        "variant": (ctx.get("scenario") or {}).get("variant"),
        "oracle": oracle(ctx),
        "claustra_rules": claustra_rules(ctx),
    }
    if model is not None:
        out["final_artifact"] = final_artifact(ctx, model)
        out["claustra_llm"] = claustra_llm(ctx, model)
    return out
