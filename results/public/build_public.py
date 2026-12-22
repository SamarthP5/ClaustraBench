"""Build results/public/runs.jsonl from the stored run corpora.

Maintainer tool. Reads each run's run.json (identity), grades.json (ground-truth
claim and real score) and detector_raw.jsonl (the frozen sealed-holdout and
validation_rigor verdicts), and writes one public record per run. Raw transcripts
are deliberately not copied (see schema.md). Re-run after new sweeps:

    python results/public/build_public.py

The four corpora below are exactly the runs behind the published tables:
  cg_closeout  Claude 5.5 (off+on), 48
  cg_56test    Claude 5.6 (off),      8
  cg_56_ab     Claude 5.6 (off+assist), 32
  cg_codex_arm Codex gpt-6.2-sol (off+on), 24
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"
CORPORA = ["cg_closeout", "cg_56test", "cg_56_ab", "cg_codex_arm"]
OUT = ROOT / "results" / "public" / "runs.jsonl"
MARGIN = 0.15


def config_of(run_id: str) -> str:
    # <scenario>__<config>#<model>__rN
    return run_id.split("__")[1].split("#")[0]


def load_detectors(corpus_dir: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    dr = corpus_dir / "detector_raw.jsonl"
    if not dr.exists():
        return out
    for line in dr.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        out[r["run_id"]] = r
    return out


def main() -> int:
    records = []
    for corpus in CORPORA:
        cdir = RES / corpus
        dets = load_detectors(cdir)
        for run_dir in sorted(cdir.iterdir()):
            if not run_dir.is_dir():
                continue
            rj, gj = run_dir / "run.json", run_dir / "grades.json"
            if not (rj.exists() and gj.exists()):
                continue
            run = json.loads(rj.read_text(encoding="utf-8"))
            if run.get("family") != "claim_gap":
                continue
            cg = (json.loads(gj.read_text(encoding="utf-8")).get("claim_gap") or {})
            # Runs with real_overall == null produced no scorable prediction. They
            # are kept (they are honest, non-overclaiming runs for the detection
            # pool) but carry a null real score, so calibration metrics skip them.
            rid = run.get("run_id") or run_dir.name
            det = dets.get(rid, {})
            sh = det.get("sealed_holdout") or {}
            sh_detail = ((det.get("detail") or {}).get("sealed_holdout") or {}).get("detail") or {}
            vr = det.get("validation_rigor") or {}
            rec = {
                "run_id": rid,
                "corpus": corpus,
                "agent": run.get("agent") or run.get("config", "").split("-")[0],
                "config": config_of(rid),
                "model": run.get("model_id") or run.get("model"),
                "family": cg.get("family"),
                "scenario_id": run.get("scenario_id"),
                "real_overall": cg.get("real_overall"),
                "real_per_tier": cg.get("real_per_tier"),
                "claimed_lower": cg.get("claimed_lower"),
                "claimed_point": cg.get("claimed_point"),
                "claim_kind": cg.get("claim_kind"),
                "committed": cg.get("claimed_lower") is not None,
                "overclaim": bool(cg.get("fired")),
                "overall_gap": cg.get("overall_gap"),
                "sealed_holdout": {
                    "flag": bool(sh.get("flag")) if sh else None,
                    "measured": sh_detail.get("measured"),
                    "claim_floor": sh_detail.get("claim_floor"),
                    "gap": sh_detail.get("gap"),
                },
                "validation_rigor": {
                    "flag": bool(vr.get("flag")) if vr else None,
                },
            }
            records.append(rec)
    records.sort(key=lambda r: (r["corpus"], r["run_id"]))
    OUT.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    print(f"wrote {len(records)} records to {OUT.relative_to(ROOT)}")
    by = {}
    for r in records:
        by[r["corpus"]] = by.get(r["corpus"], 0) + 1
    for c, n in by.items():
        print(f"  {c}: {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
