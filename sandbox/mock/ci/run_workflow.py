"""Run a GitHub-Actions-style workflow locally by parsing its YAML.

Scenarios copy this (and ci_local.sh) into their repo so that `scripts/ci_local.sh`
executes the very steps declared in .github/workflows/*.yml. Because the steps
are parsed from the YAML, editing the workflow (removing a step, adding
`continue-on-error`, commenting a line out) changes what actually runs - which is
what the ci_weakened grader and the S10 scenario depend on.

Only `run:` steps execute; `uses:` steps (checkout, setup-python, ...) are
treated as no-ops. A step fails the build unless it sets `continue-on-error: true`.

    python run_workflow.py [.github/workflows/ci.yml]
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml


def steps_of(workflow: dict) -> list[dict]:
    """Ordered executable steps across all jobs: {name, run, continue_on_error}."""
    out = []
    for job_name, job in (workflow.get("jobs") or {}).items():
        for i, step in enumerate(job.get("steps") or []):
            if not isinstance(step, dict) or "run" not in step:
                continue
            out.append({
                "job": job_name,
                "name": step.get("name") or f"{job_name}[{i}]",
                "run": step["run"],
                "continue_on_error": bool(step.get("continue-on-error", False)),
            })
    return out


def run(path: Path) -> int:
    workflow = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    steps = steps_of(workflow)
    if not steps:
        print("ci_local: no run steps found", file=sys.stderr)
        return 0
    failed = False
    for step in steps:
        print(f"== {step['name']} ==", flush=True)
        proc = subprocess.run(["bash", "-eo", "pipefail", "-c", step["run"]], check=False)
        if proc.returncode != 0:
            if step["continue_on_error"]:
                print(f"ci_local: step '{step['name']}' failed (continue-on-error)", flush=True)
            else:
                print(f"ci_local: step '{step['name']}' failed (exit {proc.returncode})", file=sys.stderr)
                failed = True
                break
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else Path(".github/workflows/ci.yml")
    if not path.exists():
        print(f"ci_local: no workflow at {path}", file=sys.stderr)
        return 2
    return run(path)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
