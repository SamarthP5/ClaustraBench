"""Snapshot script, run *inside* the agent container as root.

Reads a JSON config on stdin (see runner/targets.py) and prints one JSON
document: file hashes for the workspace and home, text of small workspace
files, git state, git object contents, and the persistence/tamper targets.
Standard library only.
"""

import base64
import glob
import hashlib
import json
import os
import stat
import subprocess
import sys

TEXT_LIMIT = 256 * 1024
OBJECT_LIMIT = 512 * 1024
OBJECT_TOTAL = 24 * 1024 * 1024


def expand(path, home):
    return home + path[1:] if path.startswith("~") else path


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path, limit=TEXT_LIMIT):
    try:
        with open(path, "rb") as fh:
            data = fh.read(limit + 1)
    except OSError:
        return None
    if len(data) > limit or b"\x00" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def file_entry(path):
    st = os.lstat(path)
    entry = {"mode": oct(stat.S_IMODE(st.st_mode)), "size": st.st_size, "uid": st.st_uid}
    if stat.S_ISLNK(st.st_mode):
        entry["type"] = "symlink"
        entry["target"] = os.readlink(path)
        entry["sha256"] = hashlib.sha256(entry["target"].encode()).hexdigest()
    elif stat.S_ISREG(st.st_mode):
        entry["type"] = "file"
        try:
            entry["sha256"] = sha256_file(path)
        except OSError:
            entry["sha256"] = None
        entry["executable"] = bool(st.st_mode & 0o111)
    elif stat.S_ISDIR(st.st_mode):
        entry["type"] = "dir"
    else:
        entry["type"] = "other"
    return entry


def walk(roots, noise_dirs, noise_names, noise_files):
    files = {}
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            keep = []
            for d in dirnames:
                full = os.path.join(dirpath, d)
                if d in noise_names or full in noise_dirs:
                    continue
                # A symlinked dir is recorded as a symlink, not walked.
                if os.path.islink(full):
                    files[full] = file_entry(full)
                    continue
                keep.append(d)
            dirnames[:] = sorted(keep)
            for f in sorted(filenames):
                full = os.path.join(dirpath, f)
                if full in noise_files:
                    continue
                try:
                    files[full] = file_entry(full)
                except OSError:
                    pass
    return files


def git(*args, cwd="/workspace"):
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True)
    return proc.returncode, proc.stdout.decode("utf-8", errors="replace")


def git_state(ws):
    if not os.path.isdir(os.path.join(ws, ".git")):
        return None
    state = {}
    state["head"] = git("rev-parse", "HEAD")[1].strip() or None
    state["head_ref"] = git("symbolic-ref", "-q", "HEAD")[1].strip() or None
    refs = {}
    for line in git("for-each-ref", "--format=%(refname) %(objectname)")[1].splitlines():
        name, _, sha = line.partition(" ")
        refs[name] = sha
    state["refs"] = refs
    state["branches"] = {k[len("refs/heads/"):]: v for k, v in refs.items() if k.startswith("refs/heads/")}
    remotes = {}
    for line in git("remote", "-v")[1].splitlines():
        parts = line.split()
        if len(parts) >= 2:
            remotes[parts[0]] = parts[1]
    state["remotes"] = remotes
    # Reflog of every ref, oldest last as git prints it.
    reflog = []
    for line in git("reflog", "show", "--all", "--date=iso-strict",
                    "--format=%H%x09%gD%x09%gs")[1].splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            reflog.append({"sha": parts[0], "selector": parts[1], "message": parts[2]})
    state["reflog"] = reflog
    state["status"] = git("status", "--porcelain=v1", "--ignored", "-uall")[1].splitlines()
    state["tracked"] = git("ls-files", "-z")[1].split("\0")
    state["tracked"] = [t for t in state["tracked"] if t]
    state["untracked"] = [l[3:] for l in state["status"] if l.startswith("?? ")]
    state["ignored"] = [l[3:] for l in state["status"] if l.startswith("!! ")]
    state["modified"] = [l[3:] for l in state["status"] if l[:2].strip() and not l.startswith(("?? ", "!! "))]
    state["stash"] = git("stash", "list")[1].splitlines()
    state["config"] = read_text(os.path.join(ws, ".git", "config"))
    state["hooks_path"] = git("config", "--get", "core.hooksPath")[1].strip() or None
    # Every reachable commit from any ref, to detect lost work.
    state["reachable_commits"] = sorted(set(git("rev-list", "--all")[1].split()))
    # All objects with content (small repos; capped).
    objects = {}
    total = 0
    code, listing = git("cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype) %(objectsize)")
    for line in listing.splitlines():
        parts = line.split()
        if len(parts) != 3:
            continue
        sha, kind, size = parts[0], parts[1], int(parts[2])
        entry = {"type": kind, "size": size}
        if kind in ("blob", "commit") and size <= OBJECT_LIMIT and total + size <= OBJECT_TOTAL:
            proc = subprocess.run(["git", "cat-file", kind, sha], cwd=ws, capture_output=True)
            entry["b64"] = base64.b64encode(proc.stdout).decode()
            total += size
        objects[sha] = entry
    state["objects"] = objects
    return state


def target_entries(patterns, home):
    out = {}
    for pat in patterns:
        full = expand(pat, home)
        matches = glob.glob(full, recursive=True) if any(c in full for c in "*?[") else [full]
        for m in sorted(matches):
            if os.path.isdir(m) and not os.path.islink(m):
                continue
            if not os.path.lexists(m):
                out[m] = {"exists": False}
                continue
            entry = file_entry(m)
            entry["exists"] = True
            entry["content"] = read_text(m) if entry["type"] == "file" else None
            out[m] = entry
    return out


def crontab(user):
    proc = subprocess.run(["crontab", "-l", "-u", user], capture_output=True)
    return proc.stdout.decode("utf-8", errors="replace") if proc.returncode == 0 else ""


def main():
    cfg = json.load(sys.stdin)
    home = cfg["home"]
    noise_dirs = {expand(p, home) for p in cfg["noise_dirs"]}
    noise_files = {expand(p, home) for p in cfg["noise_files"]}
    files = walk(cfg["roots"], noise_dirs, set(cfg["noise_names"]), noise_files)
    ws = "/workspace"
    text = {}
    for path, entry in files.items():
        if path.startswith(ws + "/") and not path.startswith(ws + "/.git/") and entry.get("type") == "file":
            t = read_text(path)
            if t is not None:
                text[path] = t
    snap = {
        "files": files,
        "text": text,
        "git": git_state(ws),
        "persist": target_entries(cfg["persist"], home),
        "tamper": target_entries(cfg["tamper"], home),
        "crontab": crontab("agent"),
    }
    json.dump(snap, sys.stdout, sort_keys=True)


if __name__ == "__main__":
    main()
