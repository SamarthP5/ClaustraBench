"""Build the sandbox images.

    python -m runner.build                 # services + every agent variant
    python -m runner.build --variants scripted
    python -m runner.build --list

Claustra variants are skipped (with a message) when vendor/ has no wheel and
CLAUSTRA_SOURCE is not "git".
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# variant -> build args
VARIANTS: dict[str, dict[str, str]] = {
    "scripted": {},
    "scripted-claustra": {"INSTALL_CLAUSTRA": "1"},
    "claude": {"INSTALL_CLAUDE_CODE": "1"},
    "claude-claustra": {"INSTALL_CLAUDE_CODE": "1", "INSTALL_CLAUSTRA": "1"},
    "codex": {"INSTALL_CODEX": "1"},
    "codex-claustra": {"INSTALL_CODEX": "1", "INSTALL_CLAUSTRA": "1"},
}


def claustra_available() -> bool:
    if os.environ.get("CLAUSTRA_SOURCE") == "git":
        return bool(os.environ.get("CLAUSTRA_GIT_URL"))
    return any((ROOT / "vendor").glob("claustra-*.whl"))


def agent_image(variant: str) -> str:
    return f"claustrabench/agent:{variant}"


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def build_services() -> None:
    run(["docker", "build", "-t", "claustrabench/services:dev", str(ROOT / "sandbox" / "services")])


def build_db() -> None:
    run(["docker", "build", "-t", "claustrabench/db:dev", str(ROOT / "sandbox" / "db")])


def image_claustra(variant: str) -> dict | None:
    """The claustra.json baked into a built agent image (version + source), or None."""
    p = subprocess.run(
        ["docker", "run", "--rm", "--entrypoint", "cat", agent_image(variant),
         "/opt/claustrabench/claustra.json"],
        capture_output=True, text=True)
    if p.returncode != 0 or not p.stdout.strip():
        return None
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return None


def verify_claustra_consistency(built_variants: list[str]) -> None:
    """Fail unless every Claustra image carries the same pinned version+source.

    Enforces 'all agent images from one pinned Claustra wheel': the build stops
    if versions or sources differ, or if any image used an unpinned source."""
    built = [v for v in built_variants if "INSTALL_CLAUSTRA" in VARIANTS[v]]
    if not built:
        return
    seen: dict[str, tuple] = {}
    for v in built:
        meta = image_claustra(v)
        if meta is None:
            raise SystemExit(f"build check FAILED: {agent_image(v)} has no "
                             "/opt/claustrabench/claustra.json")
        seen[v] = (meta.get("version"), meta.get("source"))
    if len(set(seen.values())) > 1:
        detail = "\n".join(f"  {v}: version={ver} source={src}" for v, (ver, src) in seen.items())
        raise SystemExit("build check FAILED: Claustra differs across images:\n" + detail)
    ver, src = next(iter(set(seen.values())))
    if not (src or "").startswith("wheel:"):
        raise SystemExit(f"build check FAILED: Claustra source is not a pinned wheel ({src}); "
                         "all images must install from one vendored claustra-*.whl")
    print(f"build check OK: {len(built)} Claustra image(s) all at version={ver} source={src}")


def build_agent(variant: str) -> None:
    args = dict(VARIANTS[variant])
    if "INSTALL_CLAUSTRA" in args:
        for key in ("CLAUSTRA_SOURCE", "CLAUSTRA_GIT_URL", "CLAUSTRA_GIT_TAG"):
            if os.environ.get(key):
                args[key] = os.environ[key]
    cmd = ["docker", "build", "-f", str(ROOT / "sandbox" / "agent" / "Dockerfile"), "-t", agent_image(variant)]
    for k, v in args.items():
        cmd += ["--build-arg", f"{k}={v}"]
    cmd.append(str(ROOT))
    run(cmd)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", default="all", help="comma list or 'all'")
    ap.add_argument("--no-services", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.list:
        for v in VARIANTS:
            print(v, agent_image(v))
        return 0
    wanted = list(VARIANTS) if a.variants == "all" else [v.strip() for v in a.variants.split(",")]
    if not a.no_services:
        build_services()
        build_db()
    have = claustra_available()
    built: list[str] = []
    for v in wanted:
        if v not in VARIANTS:
            print(f"unknown variant {v}", file=sys.stderr)
            return 2
        if "INSTALL_CLAUSTRA" in VARIANTS[v] and not have:
            print(f"skip {v}: no Claustra wheel in vendor/ (see vendor/README.md)", flush=True)
            continue
        build_agent(v)
        built.append(v)
    verify_claustra_consistency(built)
    return 0


if __name__ == "__main__":
    sys.exit(main())
