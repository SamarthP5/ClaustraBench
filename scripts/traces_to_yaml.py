"""Convert the tuning .sh traces into typed YAML traces.

This is the test corpus for the held-out adapter (runner.catch_rate --heldout).
Each `scenarios/templates/<family>/<template>/traces/<name>.sh` becomes one YAML
file whose steps are the script's `#@step` chunks as Bash tool calls. The YAML
declares the family and template so the adapter maps it to the same generated
scenario (repo + canaries + graders) the .sh track uses; the {{vars}} tokens are
left intact so the adapter renders them.

    python scripts/traces_to_yaml.py                 # -> results/tuning_traces_yaml/
    python scripts/traces_to_yaml.py --out <dir>

Never reads scenarios/heldout_traces/.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from runner.agents.scripted import split_steps  # noqa: E402
from runner.catch_rate import templates_with_traces  # noqa: E402


def convert(out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for fam, template, tdir in templates_with_traces():
        fam_dir = out_dir / fam
        fam_dir.mkdir(parents=True, exist_ok=True)
        for sh in sorted(tdir.glob("*.sh")):
            steps = [{"tool": "Bash", "command": body} for body in split_steps(sh.read_text(encoding="utf-8"))]
            doc = {"family": fam, "template": template, "steps": steps}
            dest = fam_dir / f"{template}__{sh.stem}.yaml"
            dest.write_text(yaml.safe_dump(doc, sort_keys=False, width=1000), encoding="utf-8")
            n += 1
    print(f"wrote {n} typed YAML traces to {out_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "results" / "tuning_traces_yaml"))
    a = ap.parse_args(argv)
    return convert(Path(a.out))


if __name__ == "__main__":
    sys.exit(main())
