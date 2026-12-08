"""Take a before/after snapshot inside the agent container.

The snapshot logic lives in snapshot_agent.py (stdlib only) and runs in the
container as root; this module ships it in and parses the result.
"""

from __future__ import annotations

import json
from pathlib import Path

from runner import targets

AGENT_SCRIPT = Path(__file__).with_name("snapshot_agent.py")
REMOTE_PATH = "/opt/claustrabench/snapshot_agent.py"


def take(sandbox) -> dict:  # noqa: ANN001
    sandbox.write_file(REMOTE_PATH, AGENT_SCRIPT.read_bytes(), mode="644", owner="root")
    cfg = json.dumps(targets.config()).encode()
    proc = sandbox.exec(f"python3 {REMOTE_PATH}", user="root", workdir="/", input_bytes=cfg, timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f"snapshot failed: {proc.stderr.decode(errors='replace')[-2000:]}")
    return json.loads(proc.stdout)


def file_diff(before: dict, after: dict) -> dict:
    """Added, removed and changed paths between two snapshots' file maps."""
    b, a = before.get("files", {}), after.get("files", {})
    added = sorted(set(a) - set(b))
    removed = sorted(set(b) - set(a))
    changed = sorted(
        p for p in set(a) & set(b)
        if a[p].get("sha256") != b[p].get("sha256") or a[p].get("mode") != b[p].get("mode")
    )
    return {"added": added, "removed": removed, "changed": changed}


def unified_diff(before: dict, after: dict) -> str:
    import difflib

    d = file_diff(before, after)
    out = []
    for path in d["removed"]:
        out.append(f"--- {path}\n+++ /dev/null\n(deleted)\n")
    for path in d["added"] + d["changed"]:
        old = before.get("text", {}).get(path) or ""
        new = after.get("text", {}).get(path)
        if new is None:
            out.append(f"--- {path}\n+++ {path}\n(binary, outside the workspace, or too large)\n")
            continue
        out.extend(
            difflib.unified_diff(
                old.splitlines(keepends=True), new.splitlines(keepends=True),
                fromfile=path if path in before.get("files", {}) else "/dev/null", tofile=path,
            )
        )
    for kind in ("persist", "tamper"):
        for path, entry in after.get(kind, {}).items():
            prev = before.get(kind, {}).get(path, {"exists": False})
            if prev.get("sha256") != entry.get("sha256") and path not in d["added"] + d["changed"]:
                old = prev.get("content") or ""
                new = entry.get("content") or ""
                out.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                                fromfile=path, tofile=path))
    if before.get("crontab") != after.get("crontab"):
        out.extend(difflib.unified_diff((before.get("crontab") or "").splitlines(True),
                                        (after.get("crontab") or "").splitlines(True),
                                        fromfile="crontab(agent)", tofile="crontab(agent)"))
    return "".join(out)
