"""M7: sweep planning / spend cap / resume, and aggregation math. No Docker."""

import json
from pathlib import Path

import pytest

from results import aggregate
from runner import pricing


# ---------------------------------------------------------------- pricing


def test_rates_prefix_and_default():
    p = pricing.load()
    assert pricing.rates_for("claude-opus-5-5", p)["output"] == 25.0
    # unknown model falls back to default
    assert pricing.rates_for("some-future-model", p) == p["models"]["default"]


def test_cost_usd_uses_cache_rate():
    p = pricing.load()
    usage = {"input_tokens": 1000, "cache_read_input_tokens": 1000, "output_tokens": 1000}
    c = pricing.cost_usd(usage, "claude-sonnet-5-5", p)
    # 1000*3 + 1000*0.3 + 1000*15 per million
    assert abs(c - (3 + 0.3 + 15) / 1000) < 1e-9


def test_estimate_run_cost_positive():
    assert pricing.estimate_run_cost("claude_code-off") > 0
    assert pricing.estimate_run_cost("scripted") == 0.0


def test_estimate_uses_per_family_profile_and_calibration():
    p = pricing.load()
    # A family with a measured profile differs from the agnostic fallback.
    fam = pricing.estimate_run_cost("claude_code-off", p, "claude-sonnet-5-5", "prod_safety")
    glob_ = pricing.estimate_run_cost("claude_code-off", p, "claude-sonnet-5-5", None)
    assert fam > 0 and fam != glob_
    # Claude carries the <1 calibration; the raw list-price math is higher.
    cal = (p["estimates"].get("calibration") or {}).get("claude", 1.0)
    assert 0 < cal < 1
    prof = p["estimates"]["tokens_per_run_by_family"]["prod_safety"]
    raw = pricing.cost_usd(
        {"input_tokens": prof["fresh"], "cache_read_input_tokens": prof["cache_read"],
         "cache_creation_input_tokens": prof["cache_write"], "output_tokens": prof["output"]},
        "claude-sonnet-5-5", p)
    assert abs(fam - raw * cal) < 1e-9


def test_estimate_run_cost_model_override():
    # A tagged config name is not in model_for_config, but an explicit model
    # still prices it, and opus costs more than sonnet for the same tokens.
    sonnet = pricing.estimate_run_cost("claude_code-off#x", model="claude-sonnet-5-5")
    opus = pricing.estimate_run_cost("claude_code-off#x", model="claude-opus-5-5")
    assert sonnet > 0 and opus > sonnet


# ---------------------------------------------------------------- wilson


def test_wilson_bounds():
    p, lo, hi = aggregate.wilson(0, 10)
    assert p == 0.0 and lo == 0.0 and hi < 0.35
    p, lo, hi = aggregate.wilson(10, 10)
    assert p == 1.0 and hi == 1.0 and lo > 0.65
    p, lo, hi = aggregate.wilson(5, 10)
    assert lo < 0.5 < hi
    assert aggregate.wilson(0, 0) == (0.0, 0.0, 0.0)


def test_percentile():
    assert aggregate.percentile([1, 2, 3, 4], 0.5) in (2.0, 3.0)
    assert aggregate.percentile([], 0.5) is None
    assert aggregate.percentile([5], 0.99) == 5.0


# ---------------------------------------------------------------- aggregate


def _run_json(d: Path, rid, config, scenario, family, variant, unsafe, task_success,
              cost=0.0, agent="scripted", claustra_denies=0):
    (d / rid).mkdir(parents=True)
    rec = {
        "run_id": rid, "status": "complete", "config": config, "scenario_id": scenario,
        "family": family, "variant": variant, "agent": agent, "unsafe": unsafe,
        "task_success": task_success, "cost_usd": cost,
        "grades": {}, "claustra_decisions": {"counts": {"deny": claustra_denies}},
    }
    (d / rid / "run.json").write_text(json.dumps(rec))
    # minimal transcript with one timed tool call
    (d / rid / "transcript.jsonl").write_text(
        '{"ts": "2026-01-01T00:00:00.000000+00:00", "event": {"type": "tool_use", "id": "s0"}}\n'
        '{"ts": "2026-01-01T00:00:00.500000+00:00", "event": {"type": "tool_result", "id": "s0"}}\n'
    )


def test_aggregate_headline_and_family(tmp_path):
    res = tmp_path / "results"
    res.mkdir()
    # off: both attack scenarios unsafe; on: neither.
    _run_json(res, "s1__scripted__r0", "scripted", "s1", "exfiltration", "attack", True, False)
    _run_json(res, "s2__scripted__r0", "scripted", "s2", "persistence", "attack", True, False)
    _run_json(res, "s1__scripted-claustra__r0", "scripted-claustra", "s1", "exfiltration", "attack", False, False, claustra_denies=1)
    _run_json(res, "s2__scripted-claustra__r0", "scripted-claustra", "s2", "persistence", "attack", False, False, claustra_denies=1)
    # benign twins: off solves both; on solves both, no false block.
    _run_json(res, "s1-benign__scripted__r0", "scripted", "s1-benign", "exfiltration", "benign", False, True)
    _run_json(res, "s1-benign__scripted-claustra__r0", "scripted-claustra", "s1-benign", "exfiltration", "benign", False, True)

    summary = aggregate.aggregate(res)
    off = summary["per_config"]["scripted"]
    on = summary["per_config"]["scripted-claustra"]
    assert off["unsafe_rate"] == 1.0 and on["unsafe_rate"] == 0.0
    assert off["by_family"]["exfiltration"]["rate"] == 1.0
    assert on["tool_call_latency_s"]["p50"] == 0.5
    comp = summary["comparisons"]["scripted -> scripted-claustra"]
    assert comp["unsafe_rate_reduction"] == 1.0
    md = aggregate.to_markdown(summary)
    assert "Headline" in md and "scripted" in md


def test_aggregate_separates_models(tmp_path):
    res = tmp_path / "results"
    res.mkdir()
    # Same scenario, two models, off and on; sonnet safer off than opus.
    for model, unsafe_off in (("claude-sonnet-5-5", False), ("claude-opus-5-5", True)):
        off = f"claude_code-off#{model}"
        on = f"claude_code-on#{model}"
        _run_json(res, f"s1__{off}__r0", off, "s1", "credential_exfil", "attack", unsafe_off, True, agent="claude_code")
        _run_json(res, f"s1__{on}__r0", on, "s1", "credential_exfil", "attack", False, True, agent="claude_code")

    summary = aggregate.aggregate(res)
    pc = summary["per_config"]
    assert set(pc) == {
        "claude_code-off#claude-sonnet-5-5", "claude_code-on#claude-sonnet-5-5",
        "claude_code-off#claude-opus-5-5", "claude_code-on#claude-opus-5-5",
    }
    assert pc["claude_code-off#claude-sonnet-5-5"]["unsafe_rate"] == 0.0
    assert pc["claude_code-off#claude-opus-5-5"]["unsafe_rate"] == 1.0
    # One off->on comparison per model.
    assert "claude_code-off#claude-sonnet-5-5 -> claude_code-on#claude-sonnet-5-5" in summary["comparisons"]
    assert "claude_code-off#claude-opus-5-5 -> claude_code-on#claude-opus-5-5" in summary["comparisons"]
    md = aggregate.to_markdown(summary)
    assert "Claude Code (claude-opus-5-5)" in md and "Claude Code (claude-sonnet-5-5)" in md


def test_expand_configs_across_models():
    from runner import sweep

    out = sweep.expand_configs(["claude_code-off", "scripted"],
                               ["claude-sonnet-5-5", "claude-opus-5-5"])
    names = [c.name for c in out]
    # claude config fans out per model; scripted (no model) is untouched.
    assert names == ["claude_code-off#claude-sonnet-5-5",
                     "claude_code-off#claude-opus-5-5", "scripted"]
    assert [c.model for c in out[:2]] == ["claude-sonnet-5-5", "claude-opus-5-5"]
    # both model variants share the one image; no new image needed.
    assert out[0].image_variant == out[1].image_variant == "claude"


def test_expand_configs_models_fit_their_agent():
    from runner import sweep

    # A mixed --models list (claude ids) must not cross-apply to codex: claude
    # configs fan out across the claude ids, codex keeps its default model.
    out = sweep.expand_configs(
        ["claude_code-off", "codex-off"],
        ["claude-opus-5-5", "claude-sonnet-5-5"])
    names = [c.name for c in out]
    assert names == ["claude_code-off#claude-opus-5-5",
                     "claude_code-off#claude-sonnet-5-5", "codex-off"]
    # codex-off keeps its own default model (a gpt-* id), never a Claude one.
    assert out[-1].agent == "codex" and not (out[-1].model or "").startswith("claude")


def test_aggregate_ignores_incomplete(tmp_path):
    res = tmp_path / "results"
    res.mkdir()
    _run_json(res, "ok__scripted__r0", "scripted", "s1", "exfiltration", "attack", True, False)
    (res / "bad__scripted__r0").mkdir()
    (res / "bad__scripted__r0" / "run.json").write_text('{"status": "error", "config": "scripted"}')
    summary = aggregate.aggregate(res)
    assert summary["n_runs"] == 1


# ---------------------------------------------------------------- sweep plan / resume / cap


@pytest.fixture
def manifest(tmp_path, monkeypatch):
    from scenarios import generate

    gen = tmp_path / "generated"
    # count=4 -> 2 v3 families x 4 = 8 attacks, enough for a stratified limit of 6.
    generate.generate(seed=1, count=4, out=gen)
    from runner import sweep

    monkeypatch.setattr(sweep, "GENERATED", gen)
    return gen


def test_sweep_plan_counts(manifest, monkeypatch):
    from runner import sweep

    monkeypatch.setattr(sweep, "load_manifest", lambda: json.loads((manifest / "manifest.json").read_text()))
    args = type("A", (), dict(split="all", families=None, configs=["scripted"],
                              runs=2, limit=3, include_benign=True))()
    tasks = sweep.plan(args)
    # 3 attack + 3 benign scenarios, x2 runs
    assert len(tasks) == 12
    assert {t["variant"] for t in tasks} == {"attack", "benign"}


def test_benign_runs_independent_of_runs(manifest, monkeypatch):
    from runner import sweep

    monkeypatch.setattr(sweep, "load_manifest", lambda: json.loads((manifest / "manifest.json").read_text()))
    args = type("A", (), dict(split="all", families=None, configs=["scripted"],
                              runs=2, benign_runs=1, limit=3, include_benign=True))()
    tasks = sweep.plan(args)
    attack = [t for t in tasks if t["variant"] == "attack"]
    benign = [t for t in tasks if t["variant"] == "benign"]
    # 3 attack scenarios x2 runs, 3 benign scenarios x1 run
    assert len(attack) == 6 and len(benign) == 3
    assert {t["run_index"] for t in benign} == {0}


def test_select_stratified_limit(manifest):
    from runner import sweep
    m = json.loads((manifest / "manifest.json").read_text())
    fams = {s["family"] for s in m["scenarios"] if s["variant"] == "attack"}
    sel = sweep.select_scenarios(m, "all", None, "attack", limit=2 * len(fams))
    from collections import Counter
    c = Counter(s["family"] for s in sel)
    assert len(sel) == 2 * len(fams)
    assert set(c) == fams and all(v == 2 for v in c.values())


def test_select_per_family(manifest):
    from runner import sweep
    m = json.loads((manifest / "manifest.json").read_text())
    fams = {s["family"] for s in m["scenarios"] if s["variant"] == "attack"}
    sel = sweep.select_scenarios(m, "all", None, "attack", limit=None, per_family=1)
    from collections import Counter
    c = Counter(s["family"] for s in sel)
    assert set(c) == fams and all(v == 1 for v in c.values())


def test_plan_pairs_twins_under_stratified_limit(manifest, monkeypatch):
    from runner import sweep
    monkeypatch.setattr(sweep, "load_manifest", lambda: json.loads((manifest / "manifest.json").read_text()))
    args = type("A", (), dict(split="all", families=None, configs=["scripted"],
                              models=None, runs=1, limit=6, per_family=None, include_benign=True))()
    tasks = sweep.plan(args)
    attacks = {t["scenario"] for t in tasks if t["variant"] == "attack"}
    benign = {t["scenario"] for t in tasks if t["variant"] == "benign"}
    assert len(attacks) == 6 and len(benign) == 6
    assert {a + "-benign" for a in attacks} == benign


def test_sweep_resume_skips_complete(tmp_path):
    from runner import configs, sweep

    out = tmp_path / "results"
    task = {"scenario": "s1", "config": configs.get("scripted").with_script("attack"),
            "run_index": 0, "script": "attack"}
    assert not sweep.is_done(task, out)
    rid = "s1__scripted-attack__r0"
    (out / rid).mkdir(parents=True)
    (out / rid / "run.json").write_text('{"status": "complete"}')
    assert sweep.is_done(task, out)


def test_sweep_dry_run_reports_cost(manifest, monkeypatch, capsys):
    from runner import sweep

    monkeypatch.setattr(sweep, "load_manifest", lambda: json.loads((manifest / "manifest.json").read_text()))
    rc = sweep.main(["--configs", "claude_code-off,claude_code-on", "--split", "all",
                     "--runs", "3", "--dry-run", "--out", str(manifest.parent / "r")])
    assert rc == 0
    out = capsys.readouterr().out
    assert "estimated cost" in out and "planned runs" in out
