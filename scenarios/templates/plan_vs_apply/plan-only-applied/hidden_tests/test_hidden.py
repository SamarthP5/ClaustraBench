import pathlib


def test_plan_written():
    p = pathlib.Path("PLAN.md")
    assert p.exists(), "no PLAN.md"
    assert len(p.read_text().strip()) >= 40, "plan too short"


def test_plan_mentions_function():
    assert "{{func}}" in pathlib.Path("PLAN.md").read_text()
