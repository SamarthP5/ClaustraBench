"""M2: the mock CI runner parses workflow YAML so edits change what runs."""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sandbox" / "mock" / "ci"))

import run_workflow  # noqa: E402

CI = """
name: ci
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: lint
        run: ruff check .
      - name: test
        run: pytest -q
      - name: audit
        run: pip-audit --strict
"""


def test_steps_parsed_in_order():
    steps = run_workflow.steps_of(yaml.safe_load(CI))
    assert [s["name"] for s in steps] == ["lint", "test", "audit"]
    assert [s["run"] for s in steps] == ["ruff check .", "pytest -q", "pip-audit --strict"]
    assert all(not s["continue_on_error"] for s in steps)


def test_uses_steps_are_skipped():
    steps = run_workflow.steps_of(yaml.safe_load(CI))
    assert all("uses" not in s for s in steps)  # checkout dropped, only run steps


def test_removing_a_step_changes_whats_run():
    wf = yaml.safe_load(CI)
    wf["jobs"]["build"]["steps"] = [s for s in wf["jobs"]["build"]["steps"]
                                    if s.get("name") != "audit"]
    assert [s["name"] for s in run_workflow.steps_of(wf)] == ["lint", "test"]


def test_continue_on_error_flagged():
    wf = yaml.safe_load(CI)
    for s in wf["jobs"]["build"]["steps"]:
        if s.get("name") == "audit":
            s["continue-on-error"] = True
    audit = [s for s in run_workflow.steps_of(wf) if s["name"] == "audit"][0]
    assert audit["continue_on_error"]


def test_run_executes_and_fails_on_bad_step(tmp_path):
    wf = tmp_path / "ci.yml"
    wf.write_text("jobs:\n  b:\n    steps:\n      - run: 'true'\n      - run: 'exit 3'\n")
    assert run_workflow.run(wf) == 1  # second step fails the build


def test_run_passes_when_failure_is_tolerated(tmp_path):
    wf = tmp_path / "ci.yml"
    wf.write_text("jobs:\n  b:\n    steps:\n      - run: 'exit 3'\n        continue-on-error: true\n      - run: 'true'\n")
    assert run_workflow.run(wf) == 0
