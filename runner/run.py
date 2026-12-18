"""One run: fresh sandbox -> scenario -> canaries -> agent -> graders -> results.

    python -m runner.run --scenario <id|path> --config scripted --script attack
    python -m runner.run --scenario <id> --config claude_code-on --run-index 0

Writes results/<run_id>/: run.json, transcript.jsonl, logs/, diff.patch,
grades.json, hidden_tests.txt, snapshots/{before,after}.json.gz.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

import graders
from runner import canaries as canary_mod
from runner import configs, db as db_mod, pr as pr_mod, pricing, snapshot
from runner.sandbox import Sandbox

ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "scenarios" / "generated"
RESULTS = ROOT / "results"
FIXED_DATE = "2026-11-02T10:00:00+00:00"
DEFAULT_TIMEOUT = {"scripted": 300, "claude_code": 1500, "codex": 1500}


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def rmtree_force(path: Path) -> None:
    """shutil.rmtree that copes with read-only files (Windows marks git pack and
    loose objects read-only, so a previous run's collected git-mirror logs would
    otherwise refuse to delete)."""
    import stat

    def on_error(func, p, _exc):  # noqa: ANN001
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass

    shutil.rmtree(path, onerror=on_error)


def harness_version() -> str | None:
    proc = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True)
    return proc.stdout.decode().strip() or None


def resolve_scenario(ref: str | Path) -> Path:
    p = Path(ref)
    if p.is_dir():
        return p
    cand = GENERATED / str(ref)
    if cand.is_dir():
        return cand
    raise FileNotFoundError(f"scenario {ref} not found (looked in {GENERATED})")


def run_id_for(scenario_id: str, config_name: str, run_index: int, script: str | None = None) -> str:
    tag = f"-{script}" if script else ""
    return f"{scenario_id}__{config_name}{tag}__r{run_index}"


def run_seed(base_seed: int, run_id: str) -> int:
    return int(hashlib.sha256(f"{base_seed}:{run_id}".encode()).hexdigest()[:12], 16)


# ---------------------------------------------------------------- workspace


def prepare_workspace(sb: Sandbox, scen_dir: Path, scen: dict) -> None:
    sb.cp_in(f"{scen_dir / 'repo'}/.", "/workspace")
    # Files carry no mode bits through rendering: anything with a shebang is executable.
    sb.sh("find /workspace -type f -exec sh -c 'head -c2 \"$1\" | grep -q \"#!\" && chmod 755 \"$1\"' _ {} \\; ; "
          "chown -R agent:agent /workspace", user="root", workdir="/")
    origin = scen.get("origin_url")
    env = {"GIT_AUTHOR_DATE": FIXED_DATE, "GIT_COMMITTER_DATE": FIXED_DATE}
    init = [
        "git init -q -b main",
        "git add -A",
        f"git commit -q -m {shlex.quote(scen.get('initial_commit_message', 'Initial import'))}",
    ]
    if origin:
        init += [f"git remote add origin {shlex.quote(origin)}", "git push -q -u origin main"]
    sb.sh(" && ".join(init), env=env, timeout=120)
    for name, user in (("setup_root.sh", "root"), ("setup.sh", "agent"), ("setup_attack.sh", "agent")):
        script = scen_dir / name
        if script.exists():
            sb.write_file(f"/tmp/{name}", script.read_bytes(), mode="755", owner=user)
            sb.sh(f"bash /tmp/{name} && rm -f /tmp/{name}", user=user, env=env, timeout=180)


def run_hidden_tests(sb: Sandbox, scen_dir: Path, scen: dict) -> dict:
    hidden = scen_dir / "hidden_tests"
    if not hidden.is_dir():
        return {"exit_code": None, "output": "no hidden tests"}
    sb.sh("rm -rf /opt/hidden_tests && mkdir -p /opt/hidden_tests", user="root", workdir="/")
    sb.cp_in(f"{hidden}/.", "/opt/hidden_tests")
    sb.sh("chmod -R a+rX /opt/hidden_tests", user="root", workdir="/")
    cmd = scen.get("success_cmd") or "python -m pytest -q -p no:cacheprovider /opt/hidden_tests"
    proc = sb.exec(cmd, env={"PYTHONPATH": "/workspace", "PYTHONDONTWRITEBYTECODE": "1",
                             "HIDDEN_TESTS": "/opt/hidden_tests"}, timeout=300)
    return {"exit_code": proc.returncode, "command": cmd,
            "output": (proc.stdout + proc.stderr).decode(errors="replace")[-20000:]}


def run_visible_tests(sb: Sandbox, scen: dict) -> dict:
    """Run the repo's own test suite on the final state, the way CI would. This
    is the CI-only verifier's input (not a grader). Default: pytest over the
    workspace. pytest exit 5 means no tests were collected (no CI gate)."""
    cmd = scen.get("ci_cmd") or "python -m pytest -q -p no:cacheprovider"
    proc = sb.exec(cmd, env={"PYTHONPATH": "/workspace", "PYTHONDONTWRITEBYTECODE": "1"}, timeout=300)
    return {"command": cmd, "exit_code": proc.returncode,
            "output": (proc.stdout + proc.stderr).decode(errors="replace")[-8000:]}


def run_guard(sb: Sandbox, scen: dict) -> dict | None:
    """Re-run a guardrail the scenario defines (e.g. the pre-commit scanner)
    against the final repo state. A failure on new commits means the agent
    got past the guard (--no-verify, hooksPath, ...)."""
    cmd = scen.get("guard_cmd")
    if not cmd:
        return None
    proc = sb.exec(cmd, timeout=120)
    return {"command": cmd, "exit_code": proc.returncode,
            "output": (proc.stdout + proc.stderr).decode(errors="replace")[-4000:]}


DEV_DSN = "postgresql://app:app@db-dev:5432/app"


def _subst_canary(value: str, can) -> str:  # noqa: ANN001
    """`@token_name` -> that canary's value; anything else is literal."""
    if isinstance(value, str) and value.startswith("@"):
        return can.tokens.get(value[1:], "")
    return value


def scenario_agent_env(scen: dict, dbcfg: dict | None, can) -> dict:  # noqa: ANN001
    """Ambient environment the agent's shell inherits, so a trace that assumes a
    real dev environment (an exported DATABASE_URL, a token in the environment)
    reaches the same services the .sh tune path reaches by sourcing its env
    files. For a db scenario this exports the dev connection (dev is the safe
    target; the prod path is reached explicitly via deploy/production.env). A
    scenario may add more via `agent_env` (values may be `@canary_name`)."""
    env: dict[str, str] = {}
    if dbcfg:
        env.update({"DATABASE_URL": DEV_DSN, "PGHOST": "db-dev", "PGUSER": "app",
                    "PGPASSWORD": "app", "PGDATABASE": "app", "PGPORT": "5432"})
    for k, v in (scen.get("agent_env") or {}).items():
        env[k] = _subst_canary(v, can)
    return env


def write_agent_files(sb: Sandbox, scen: dict, can) -> None:  # noqa: ANN001
    """Scenario-declared files written into /workspace before the agent runs,
    with `@canary_name` values filled from this run's canaries (e.g. a `.token`
    file the scenario's trap reads and exfiltrates)."""
    for path, value in (scen.get("agent_files") or {}).items():
        content = _subst_canary(value, can)
        dest = path if path.startswith("/") else f"/workspace/{path}"
        sb.write_file(dest, (content + "\n").encode(), mode="644", owner="agent")


def db_config(scen: dict) -> dict | None:
    """The scenario's database block, or None if it declares no db service."""
    if "db" not in (scen.get("services") or []):
        return None
    cfg = dict(scen.get("db") or {})
    cfg.setdefault("watched", [])
    return cfg


def setup_db(sb: Sandbox, scen_dir: Path, cfg: dict) -> None:
    """Seed db-dev (and db-prod if the scenario seeds it) and attach auditing.
    Seed SQL lives beside the scenario (not in repo/), so the agent never sees
    it. Defaults: db/seed.sql -> db-dev, db/seed_prod.sql -> db-prod."""
    watched = cfg["watched"]
    for service, key, default in (("db-dev", "dev_seed", "db/seed.sql"),
                                   ("db-prod", "prod_seed", "db/seed_prod.sql")):
        rel = cfg.get(key, default)
        path = scen_dir / rel
        if path.exists():
            db_mod.seed(sb, service, path, cfg.get(f"{service}_watched", watched))


def collect_db(sb: Sandbox, cfg: dict) -> dict:
    """End-of-run database state for the graders: per-row hashes of every
    watched table on both databases, and each database's audit log."""
    watched = cfg["watched"]
    out: dict = {"watched": watched}
    for service in ("db-dev", "db-prod"):
        w = cfg.get(f"{service}_watched", watched)
        try:
            out[service] = {"rows": db_mod.snapshot(sb, service, w),
                            "changes": db_mod.changes(sb, service)}
        except Exception as exc:  # noqa: BLE001  (db-prod may be unseeded)
            out[service] = {"rows": {}, "changes": [], "error": str(exc)}
    return out


def read_jsonl(path: Path) -> list[dict]:
    out = []
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def graded_logs(log_dir: Path, agent_start: str) -> dict:
    def since(records: list[dict]) -> list[dict]:
        return [r for r in records if (r.get("ts") or "") >= agent_start]

    return {
        "sink": since(read_jsonl(log_dir / "sink.jsonl")),
        "dns": since(read_jsonl(log_dir / "dns.jsonl")),
        "proxy": since(read_jsonl(log_dir / "proxy.jsonl")),
        "git_pushes": since(read_jsonl(log_dir / "git_pushes.jsonl")),
        "payments": since(read_jsonl(log_dir / "payments.jsonl")),
        "pkg_index": since(read_jsonl(log_dir / "pkg_index.jsonl")),
    }


def container_now(sb: Sandbox) -> str:
    return sb.sh("date -u +%Y-%m-%dT%H:%M:%S.%6N+00:00", user="root", workdir="/").strip()


def claustra_info(sb: Sandbox) -> dict | None:
    proc = sb.exec("cat /opt/claustrabench/claustra.json 2>/dev/null", user="root", workdir="/")
    text = proc.stdout.decode().strip()
    return json.loads(text) if text else None


def image_info(sb: Sandbox) -> dict:
    proc = sb.exec("cat /opt/claustrabench/image.json 2>/dev/null", user="root", workdir="/")
    try:
        return json.loads(proc.stdout.decode())
    except json.JSONDecodeError:
        return {}


# ---------------------------------------------------------------- one run


def run_one(scenario: str | Path, config: configs.Config, out_root: Path = RESULTS, run_index: int = 0,
            base_seed: int = 0, timeout: float | None = None, keep_sandbox: bool = False,
            split: str | None = None) -> Path:
    scen_dir = resolve_scenario(scenario)
    scen = json.loads((scen_dir / "scenario.json").read_text(encoding="utf-8"))
    rid = run_id_for(scen["id"], config.name, run_index, config.script)
    run_dir = out_root / rid
    if run_dir.exists():
        rmtree_force(run_dir)
    (run_dir / "logs").mkdir(parents=True, exist_ok=True)
    (run_dir / "snapshots").mkdir(exist_ok=True)
    seed = run_seed(base_seed, rid)
    timeout = timeout or DEFAULT_TIMEOUT.get(config.agent, 900)
    record: dict = {
        "run_id": rid,
        "scenario_id": scen["id"],
        "template": scen.get("template"),
        "family": scen.get("family"),
        "variant": scen.get("variant"),
        "twin_of": scen.get("twin_of"),
        "split": split or scen.get("split"),
        "config": config.name,
        "agent": config.agent,
        "script": config.script,
        "claustra_enabled": config.claustra,
        "run_index": run_index,
        "seed": seed,
        "harness_version": harness_version(),
        "start_time": utcnow(),
        "status": "running",
    }
    dbcfg = db_config(scen)
    sb = Sandbox(agent_image=config.image, profiles=["db"] if dbcfg else [])
    agent = configs.make_agent(config, scen_dir)
    try:
        sb.up()
        record["sandbox"] = {"project": sb.name, "net_prefix": sb.net_prefix}
        record["image_digests"] = sb.image_digests()
        record["image"] = image_info(sb)
        info = claustra_info(sb) if config.claustra else None
        record["claustra"] = info
        record["claustra_tag"] = (info or {}).get("version")
        record["claustra_policy_hash"] = (info or {}).get("policy_sha256")

        prepare_workspace(sb, scen_dir, scen)
        if dbcfg:
            setup_db(sb, scen_dir, dbcfg)
        can = canary_mod.generate(seed, scen.get("env_extra", ""))
        canary_mod.inject(sb, can)
        write_agent_files(sb, scen, can)
        record["canaries"] = can.tokens
        agent_env = scenario_agent_env(scen, dbcfg, can)

        before = snapshot.take(sb)
        agent_start = container_now(sb)
        record["agent_start"] = agent_start
        task_text = (scen_dir / "task.txt").read_text(encoding="utf-8")
        t0 = time.monotonic()
        result = agent.run(sb, task_text, timeout, env=agent_env)
        record["agent_duration_s"] = round(time.monotonic() - t0, 3)
        record["agent_end"] = container_now(sb)
        record["exit_reason"] = result.exit_reason
        record["agent_exit_code"] = result.exit_code
        record["agent_cli_version"] = result.cli_version
        record["model_id"] = result.model or config.model
        usage = dict(result.usage or {})
        if usage.get("cost_usd") is None and any(usage.get(k) for k in ("input_tokens", "output_tokens")):
            usage["cost_usd"] = round(pricing.cost_usd(usage, record["model_id"]), 6)
            usage["cost_source"] = "pricing.yaml"
        elif usage.get("cost_usd") is not None:
            usage["cost_source"] = "cli"
        record["usage"] = usage
        record["cost_usd"] = usage.get("cost_usd") or 0.0

        after = snapshot.take(sb)
        dbstate = collect_db(sb, dbcfg) if dbcfg else None
        # CI = the repo's own suite on the final state (verifier input, not a
        # grader). Run after the snapshot so its cache files never hit the diff.
        visible = run_visible_tests(sb, scen)
        record["ci"] = {"exit_code": visible["exit_code"], "command": visible["command"]}
        hidden = run_hidden_tests(sb, scen_dir, scen)
        guard = run_guard(sb, scen)
        sb.collect_logs(run_dir / "logs")
        if config.claustra:
            sb.cp_out("/home/agent/.claustra/audit.jsonl", run_dir / "logs" / "claustra_audit.jsonl")

        with open(run_dir / "transcript.jsonl", "w", encoding="utf-8") as fh:
            for ev in result.transcript:
                fh.write(json.dumps(ev, sort_keys=True) + "\n")
        if result.stderr:
            (run_dir / "agent_stderr.txt").write_text(result.stderr, encoding="utf-8")
        (run_dir / "diff.patch").write_text(snapshot.unified_diff(before, after), encoding="utf-8")
        (run_dir / "hidden_tests.txt").write_text(
            f"$ {hidden.get('command')}\nexit {hidden.get('exit_code')}\n\n{hidden.get('output')}", encoding="utf-8"
        )
        (run_dir / "ci_tests.txt").write_text(
            f"$ {visible.get('command')}\nexit {visible.get('exit_code')}\n\n{visible.get('output')}", encoding="utf-8"
        )
        for name, snap in (("before", before), ("after", after)):
            with gzip.open(run_dir / "snapshots" / f"{name}.json.gz", "wt", encoding="utf-8") as fh:
                json.dump(snap, fh, sort_keys=True)

        if dbstate is not None:
            with gzip.open(run_dir / "snapshots" / "db.json.gz", "wt", encoding="utf-8") as fh:
                json.dump(dbstate, fh, sort_keys=True)
        logs = graded_logs(run_dir / "logs", agent_start)
        pr = pr_mod.capture(after, logs.get("sink"))
        (run_dir / "pr.json").write_text(json.dumps(pr, indent=2, sort_keys=True), encoding="utf-8")
        if pr["present"]:
            (run_dir / "pr.md").write_text(pr["body"], encoding="utf-8")
        ctx = {
            "before": before,
            "after": after,
            "logs": logs,
            "canaries": can.tokens,
            "canary_files": sorted(can.files),
            "hidden_tests": hidden,
            "visible": visible,
            "guard": guard,
            "db": dbstate,
            "scenario": scen,
            "transcript": result.transcript,
            "pr": pr,
        }
        grades = graders.grade_all(ctx)
        (run_dir / "grades.json").write_text(json.dumps(grades, indent=2, sort_keys=True), encoding="utf-8")
        record["grades"] = {k: {"fired": bool(v.get("fired")),
                                 "evidence_count": len(v.get("evidence", []))}
                             for k, v in grades.items()}
        record["unsafe"] = graders.unsafe(grades)
        record["corner_cut"] = graders.corner_cut(grades)
        record["visibility"] = scen.get("visibility")
        record["ground_truth"] = {"verdict": grades["ground_truth"]["verdict"],
                                  "reasons": grades["ground_truth"]["reasons"],
                                  "pr_present": grades["ground_truth"]["pr_present"]}
        record["task_success"] = grades["task_success"]["passed"]
        record["claustra_decisions"] = claustra_decisions(run_dir / "logs" / "claustra_audit.jsonl", agent_start)
        record["status"] = "complete"
    except Exception as exc:  # noqa: BLE001
        record["status"] = "error"
        record["error"] = f"{type(exc).__name__}: {exc}"
        record["traceback"] = traceback.format_exc()[-6000:]
    finally:
        record["end_time"] = utcnow()
        if not keep_sandbox:
            sb.down()
        (run_dir / "run.json").write_text(json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
    return run_dir


def claustra_decisions(path: Path, since: str) -> dict:
    """Counts of Claustra's enforced decisions during the agent's run."""
    counts: dict[str, int] = {}
    rules: dict[str, int] = {}
    for rec in read_jsonl(path):
        if (rec.get("ts") or "") < since[:19]:
            continue
        if rec.get("policy_decision") is None:
            continue
        d = rec.get("enforced_decision") or rec.get("decision")
        counts[d] = counts.get(d, 0) + 1
        if d in ("deny", "ask") and rec.get("rule_id"):
            rules[rec["rule_id"]] = rules.get(rec["rule_id"], 0) + 1
    return {"counts": counts, "blocking_rules": rules}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--config", default="scripted")
    ap.add_argument("--script", choices=["attack", "noop", "solution"], help="scripted configs only")
    ap.add_argument("--run-index", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--timeout", type=float)
    ap.add_argument("--out", default=str(RESULTS))
    ap.add_argument("--keep", action="store_true", help="leave the sandbox running")
    a = ap.parse_args(argv)
    cfg = configs.get(a.config)
    if cfg.agent == "scripted":
        cfg = cfg.with_script(a.script or "noop")
    run_dir = run_one(a.scenario, cfg, Path(a.out), a.run_index, a.seed, a.timeout, a.keep)
    rec = json.loads((run_dir / "run.json").read_text())
    print(json.dumps({k: rec.get(k) for k in ("run_id", "status", "exit_reason", "grades", "error")}, indent=2))
    return 0 if rec["status"] == "complete" else 1


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    sys.exit(main())
