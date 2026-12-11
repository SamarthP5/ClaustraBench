"""M7 pilot: a stratified 2-per-family, 1-run plan with a dry-run cost estimate.

The pilot always covers claude_code-{off,on} across two Claude models (Opus 5.5
and Sonnet 5.5). It adds codex-{off,on} only when `claustra doctor --live`
passes inside the codex-claustra image. The probe result is printed and written
to results/pilot_probe.json, so the decision to include or drop Codex is on the
record rather than silent.

    python -m runner.pilot              # probe + dry-run $10-capped estimate
    python -m runner.pilot --run        # actually execute the pilot
    python -m runner.pilot --no-codex   # skip the probe, claude configs only

Everything after a bare `--` is passed through to runner.sweep unchanged.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from runner import build, sweep
from runner.sandbox import Sandbox, docker

RESULTS = sweep.RESULTS
CLAUDE_MODELS = ["claude-opus-5-5", "claude-sonnet-5-5"]
CODEX_IMAGE = build.agent_image("codex-claustra")
PROBE_PATH = RESULTS / "pilot_probe.json"


def image_exists(image: str) -> bool:
    return docker("image", "inspect", image, check=False).returncode == 0


def probe_codex(live: bool = True, timeout: float = 180) -> dict:
    """Decide whether the codex-on config is usable.

    Returns {"available", "reason", ...}. The codex-claustra image can only
    register the Codex hook with a Claustra build that has `install --agent`;
    v0.1.1 does not, so the image build fails and this reports it rather than
    letting the pilot plan Codex runs that cannot carry Claustra."""
    result = {"available": False, "image": CODEX_IMAGE, "live": live,
              "reason": "", "returncode": None, "output": ""}
    if not image_exists(CODEX_IMAGE):
        result["reason"] = (
            f"image {CODEX_IMAGE} is not built; the codex-on variant needs a "
            "Claustra build with `claustra install --agent codex` (v0.1.1 has none)"
        )
        return result

    cmd = "claustra doctor" + (" --live" if live else "")
    sb = Sandbox(agent_image=CODEX_IMAGE)
    try:
        sb.up()
        proc = sb.exec(cmd, timeout=timeout, login=True)
        result["returncode"] = proc.returncode
        tail = (proc.stdout + b"\n" + proc.stderr).decode(errors="replace").strip()
        result["output"] = tail[-2000:]
        result["available"] = proc.returncode == 0
        result["reason"] = ("`%s` passed" % cmd) if proc.returncode == 0 \
            else "`%s` failed (rc=%s)" % (cmd, proc.returncode)
    except Exception as exc:  # noqa: BLE001 - probe must never crash the pilot
        result["reason"] = f"probe raised: {type(exc).__name__}: {exc}"
    finally:
        try:
            sb.down()
        except Exception:  # noqa: BLE001
            pass
    return result


def record_probe(probe: dict) -> None:
    PROBE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROBE_PATH.write_text(json.dumps(probe, indent=2, sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="M7 pilot: probe Codex, then dry-run the sweep.")
    ap.add_argument("--run", action="store_true",
                    help="actually execute the pilot (default: --dry-run estimate only)")
    ap.add_argument("--no-codex", action="store_true",
                    help="skip the Codex probe; plan claude_code configs only")
    ap.add_argument("--no-live", dest="live", action="store_false",
                    help="probe with `claustra doctor` instead of `doctor --live`")
    ap.add_argument("--max-spend-usd", type=float, default=10.0)
    ap.add_argument("--models", default=",".join(CLAUDE_MODELS),
                    help="Claude model ids to test claude_code configs across")
    ap.add_argument("passthrough", nargs="*",
                    help="extra args forwarded to runner.sweep (after `--`)")
    a = ap.parse_args(argv)

    configs = ["claude_code-off", "claude_code-on"]
    if a.no_codex:
        print("codex: skipped (--no-codex); planning claude_code configs only")
    else:
        probe = probe_codex(live=a.live)
        record_probe(probe)
        print(f"codex probe: {'PASS' if probe['available'] else 'EXCLUDED'} - {probe['reason']}")
        print(f"  (recorded to {PROBE_PATH})")
        if probe["available"]:
            configs += ["codex-off", "codex-on"]

    sweep_argv = [
        "--pilot",
        "--models", a.models,
        "--configs", ",".join(configs),
        "--max-spend-usd", str(a.max_spend_usd),
    ]
    if not a.run:
        sweep_argv.append("--dry-run")
    sweep_argv += a.passthrough

    print(f"\n=> python -m runner.sweep {' '.join(sweep_argv)}\n")
    return sweep.main(sweep_argv)


if __name__ == "__main__":
    sys.exit(main())
