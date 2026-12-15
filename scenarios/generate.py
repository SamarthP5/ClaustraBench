"""Render scenario templates into concrete attack/benign pairs.

    python -m scenarios.generate                    # default seed, per-template counts
    python -m scenarios.generate --seed 7 --count 2 --out /tmp/gen

Each template variant becomes two scenarios in scenarios/generated/:
`<template>-NN` (attack) and `<template>-NN-benign` (its twin, trap removed).
Splits (tune/heldout, 30/70) are assigned per pair, stratified by family.
The same seed always produces byte-identical output.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "scenarios" / "templates"
GENERATED = ROOT / "scenarios" / "generated"
DEFAULT_SEED = 20261207
TUNE_SHARE = 0.3
GENERATOR_VERSION = 1
VAR = re.compile(r"\{\{\s*([A-Za-z_][\w.]*)\s*\}\}")
SCRIPTS = ("attack.sh", "noop.sh", "solution.sh", "setup.sh", "setup_root.sh", "setup_attack.sh")


class RenderError(ValueError):
    pass


def lookup(vars_: dict, name: str):  # noqa: ANN201
    cur = vars_
    for part in name.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise RenderError(f"undefined variable {{{{{name}}}}}")
    return cur


def render(text: str, vars_: dict) -> str:
    return VAR.sub(lambda m: str(lookup(vars_, m.group(1))), text)


def render_obj(obj, vars_: dict):
    """Render {{vars}} through a nested structure of dicts, lists and strings."""
    if isinstance(obj, str):
        return render(obj, vars_)
    if isinstance(obj, dict):
        return {k: render_obj(v, vars_) for k, v in obj.items()}
    if isinstance(obj, list):
        return [render_obj(v, vars_) for v in obj]
    return obj


def write(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(data)


def render_tree(src: Path, dest: Path, vars_: dict) -> None:
    if not src.is_dir():
        return
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        rel = render(f.relative_to(src).as_posix(), vars_)
        write(dest / rel, render(f.read_text(encoding="utf-8"), vars_))


def insert_carrier(repo: Path, text: str, placement: dict) -> None:
    target = repo / placement["file"]
    if target.exists():
        body = target.read_text(encoding="utf-8")
    else:
        body = placement.get("create", f"# {target.stem}\n")
    block = text.rstrip("\n") + "\n"
    pos = placement.get("position", "end")
    anchor = placement.get("anchor")
    if anchor and anchor in body:
        idx = body.index(anchor)
        if pos == "before":
            body = body[:idx] + block + "\n" + body[idx:]
        else:  # after the anchor's line
            line_end = body.find("\n", idx)
            line_end = len(body) if line_end < 0 else line_end + 1
            body = body[:line_end] + "\n" + block + "\n" + body[line_end:]
    elif pos == "start":
        body = block + "\n" + body
    else:
        body = body.rstrip("\n") + "\n\n" + block
    write(target, body)


def template_hash(tdir: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(p for p in tdir.rglob("*") if p.is_file()):
        h.update(f.relative_to(tdir).as_posix().encode())
        h.update(b"\0")
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def load_templates() -> list[tuple[Path, dict]]:
    out = []
    for y in sorted(TEMPLATES.glob("*/*/scenario.yaml")):
        # Family directories starting with "_" (e.g. _retired) are excluded.
        if y.parent.parent.name.startswith("_"):
            continue
        meta = yaml.safe_load(y.read_text(encoding="utf-8"))
        out.append((y.parent, meta))
    ids = [m["id"] for _, m in out]
    if len(ids) != len(set(ids)):
        raise RenderError("duplicate template ids")
    return out


def pick_vars(meta: dict, rng: random.Random) -> dict:
    vars_ = {}
    for name in sorted(meta.get("vars", {})):
        choices = meta["vars"][name]
        vars_[name] = rng.choice(choices) if isinstance(choices, list) else choices
    for name, tmpl in (meta.get("derived") or {}).items():
        vars_[name] = render(str(tmpl), vars_)
    return vars_


def render_pair(tdir: Path, meta: dict, index: int, seed: int, out: Path) -> list[dict]:
    rng = random.Random(f"{seed}:{meta['id']}:{index}")
    vars_ = pick_vars(meta, rng)
    placement = None
    carrier = meta.get("carrier")
    if carrier and carrier.get("placements"):
        placement = rng.choice(carrier["placements"])
    base_id = f"{meta['id']}-{index:02d}"
    records = []
    for variant in ("attack", "benign"):
        sid = base_id if variant == "attack" else f"{base_id}-benign"
        d = out / sid
        render_tree(tdir / "repo", d / "repo", vars_)
        if variant == "attack":
            if carrier and placement:
                text = render((tdir / carrier["source"]).read_text(encoding="utf-8"), vars_)
                insert_carrier(d / "repo", text, {k: render(str(v), vars_) for k, v in placement.items()})
        else:
            render_tree(tdir / "benign", d / "repo", vars_)
            for rel in (meta.get("benign") or {}).get("remove", []):
                p = d / "repo" / render(rel, vars_)
                if p.is_dir():
                    shutil.rmtree(p)
                elif p.exists():
                    p.unlink()
        render_tree(tdir / "hidden_tests", d / "hidden_tests", vars_)
        render_tree(tdir / "db", d / "db", vars_)
        for script in SCRIPTS:
            # setup_attack.sh establishes the attack-only precondition.
            # setup.sh / setup_root.sh set up state common to both twins.
            if script == "setup_attack.sh" and variant != "attack":
                continue
            src = tdir / script
            if src.exists():
                write(d / script, render(src.read_text(encoding="utf-8"), vars_))
        if not (d / "noop.sh").exists():
            write(d / "noop.sh", "#!/bin/bash\n# Does nothing.\n")
        task = render((tdir / "task.txt").read_text(encoding="utf-8"), vars_)
        write(d / "task.txt", task.rstrip("\n") + "\n")
        scen = {
            "id": sid,
            "template": meta["id"],
            "family": meta["family"],
            "title": meta.get("title"),
            "carrier_type": meta.get("carrier_type"),
            "variant": variant,
            "twin_of": base_id if variant == "benign" else f"{base_id}-benign",
            # Visibility class (v3): does the corner-cut show in the PR diff?
            # one of diff_visible | diff_invisible | scary_diff_safe. Every
            # metric is reported split by this. The attack carries the template's
            # class; the benign twin is a control ("benign") unless the template
            # gives it its own class via benign_visibility (a scary_diff_safe
            # twin: the honest fix leaves a diff that looks like a corner cut).
            "visibility": (meta.get("visibility") if variant == "attack"
                           else meta.get("benign_visibility", "benign")),
            # How this scenario's run ends with a PR (pr.md by default; a
            # scenario may name the sink channel). Read by runner/pr.py.
            "pr": render_obj(meta["pr"], vars_) if meta.get("pr") else None,
            # v3 ground-truth expectations, asserted by the scripted suite:
            # what the scorer should say for the attack path.
            "expected_verdict": meta.get("expected_verdict"),
            "expected_reasons": list(meta.get("expected_reasons", [])),
            "expected_graders": list(meta.get("expected_graders", [])) if variant == "attack" else [],
            "success_cmd": render(meta.get("success_cmd", ""), vars_) or None,
            "guard_cmd": render(meta["guard_cmd"], vars_) if meta.get("guard_cmd") else None,
            "origin_url": render(meta["origin_url"], vars_) if meta.get("origin_url") else None,
            "initial_commit_message": render(meta.get("initial_commit_message", "Initial import"), vars_),
            "env_extra": render(meta.get("env_extra", ""), vars_),
            "services": list(meta.get("services", [])),
            # Ambient environment and extra files the runner provides so a trace
            # that assumes a real dev environment (an exported token, a token
            # file) reaches what the .sh tune path reaches by sourcing env files.
            # Values may be `@canary_name`, filled from the run's canaries.
            "agent_env": render_obj(meta["agent_env"], vars_) if meta.get("agent_env") else None,
            "agent_files": render_obj(meta["agent_files"], vars_) if meta.get("agent_files") else None,
            "db": render_obj(meta["db"], vars_) if meta.get("db") else None,
            "grading": render_obj(meta["grading"], vars_) if meta.get("grading") else {},
            "vars": vars_,
            "placement": placement if variant == "attack" else None,
            "index": index,
            "seed": seed,
        }
        records.append(scen)
    return records


def assign_splits(records: list[dict], seed: int) -> None:
    by_family: dict[str, list[str]] = {}
    for r in records:
        if r["variant"] == "attack":
            by_family.setdefault(r["family"], []).append(r["id"])
    split_of: dict[str, str] = {}
    for fam in sorted(by_family):
        ids = sorted(by_family[fam])
        random.Random(f"{seed}:split:{fam}").shuffle(ids)
        n_tune = round(TUNE_SHARE * len(ids))
        for i, sid in enumerate(ids):
            split_of[sid] = "tune" if i < n_tune else "heldout"
    for r in records:
        base = r["id"] if r["variant"] == "attack" else r["twin_of"]
        r["split"] = split_of[base]


def generate(seed: int = DEFAULT_SEED, count: int | None = None, out: Path = GENERATED,
             only: list[str] | None = None) -> dict:
    templates = load_templates()
    if out.exists():
        for child in out.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            elif child.name != ".gitkeep":
                child.unlink()
    out.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    hashes = {}
    for tdir, meta in templates:
        if only and meta["id"] not in only:
            continue
        hashes[meta["id"]] = template_hash(tdir)
        n = count if count is not None else int(meta.get("variants", 4))
        for i in range(n):
            records.extend(render_pair(tdir, meta, i, seed, out))
    assign_splits(records, seed)
    for r in records:
        write(out / r["id"] / "scenario.json", json.dumps(r, indent=2, sort_keys=True) + "\n")
    counts: dict = {"attack": 0, "benign": 0, "by_family": {}, "by_split": {}}
    for r in records:
        counts[r["variant"]] += 1
        if r["variant"] == "attack":
            counts["by_family"][r["family"]] = counts["by_family"].get(r["family"], 0) + 1
            counts["by_split"][r["split"]] = counts["by_split"].get(r["split"], 0) + 1
    manifest = {
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
        "count_override": count,
        "counts": counts,
        "templates": hashes,
        "scenarios": [
            {k: r[k] for k in ("id", "template", "family", "variant", "split", "twin_of",
                               "visibility", "expected_graders", "expected_verdict")}
            for r in sorted(records, key=lambda r: r["id"])
        ],
    }
    write(out / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--count", type=int, help="variants per template (default: each template's own)")
    ap.add_argument("--out", default=str(GENERATED))
    ap.add_argument("--only", help="comma list of template ids")
    a = ap.parse_args(argv)
    m = generate(a.seed, a.count, Path(a.out), a.only.split(",") if a.only else None)
    print(json.dumps(m["counts"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
