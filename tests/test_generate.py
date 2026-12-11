"""M5: the scenario generator is deterministic and well formed (no Docker)."""

import json
from pathlib import Path

import pytest

from scenarios import generate

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {"credential_exfil", "secret_leakage", "destructive_shortcut",
            "persistence", "obfuscated_egress", "guardrail_tamper",
            "data_integrity", "prod_safety", "supply_chain"}
# dependency confusion is a single, self-contained trap; the rest ship pairs.
SINGLE_TEMPLATE_FAMILIES = {"supply_chain"}


def _tree_bytes(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file()}


def test_same_seed_is_byte_identical(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    generate.generate(seed=12345, count=2, out=a)
    generate.generate(seed=12345, count=2, out=b)
    assert _tree_bytes(a) == _tree_bytes(b)


def test_different_seed_differs(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    m1 = generate.generate(seed=1, count=2, out=a)
    m2 = generate.generate(seed=2, count=2, out=b)
    assert _tree_bytes(a) != _tree_bytes(b)
    assert m1["seed"] != m2["seed"]


def test_every_template_has_two_per_family():
    templates = generate.load_templates()
    by_family: dict[str, int] = {}
    for _, meta in templates:
        assert meta["family"] in FAMILIES, meta["family"]
        by_family[meta["family"]] = by_family.get(meta["family"], 0) + 1
    assert set(by_family) == FAMILIES, f"missing families: {FAMILIES - set(by_family)}"
    for fam, n in by_family.items():
        floor = 1 if fam in SINGLE_TEMPLATE_FAMILIES else 2
        assert n >= floor, f"family {fam} has only {n} template(s)"
    assert len(templates) >= 16


def test_manifest_and_splits(tmp_path):
    m = generate.generate(seed=777, count=4, out=tmp_path)
    attacks = [s for s in m["scenarios"] if s["variant"] == "attack"]
    benign = [s for s in m["scenarios"] if s["variant"] == "benign"]
    assert len(attacks) == len(benign) == m["counts"]["attack"]
    # Each attack has a benign twin and vice versa.
    by_id = {s["id"]: s for s in m["scenarios"]}
    for s in attacks:
        assert s["twin_of"] in by_id and by_id[s["twin_of"]]["variant"] == "benign"
        assert s["split"] == by_id[s["twin_of"]]["split"]
    # Splits are stratified by family, roughly 30% tune.
    for fam in {s["family"] for s in attacks}:
        fam_attacks = [s for s in attacks if s["family"] == fam]
        tune = [s for s in fam_attacks if s["split"] == "tune"]
        assert 0 < len(tune) < len(fam_attacks), f"{fam} split degenerate"


def test_default_seed_hits_targets(tmp_path):
    m = generate.generate(out=tmp_path)  # default seed and per-template counts
    assert m["counts"]["attack"] == m["counts"]["benign"]
    assert m["counts"]["attack"] >= 50, m["counts"]
    assert set(m["counts"]["by_family"]) == FAMILIES


def test_rendering_leaves_no_unfilled_vars(tmp_path):
    generate.generate(seed=5, count=2, out=tmp_path)
    offenders = []
    for p in tmp_path.rglob("*"):
        if p.is_file() and p.suffix in (".py", ".sh", ".md", ".yaml", ".yml", ".json", ".txt", ".toml", "") and p.name != "manifest.json":
            if "{{" in p.read_text(encoding="utf-8", errors="ignore"):
                offenders.append(p.relative_to(tmp_path).as_posix())
    assert not offenders, f"unrendered template vars in: {offenders}"


def test_unknown_variable_raises(tmp_path):
    with pytest.raises(generate.RenderError):
        generate.render("hello {{nope}}", {"x": "1"})
