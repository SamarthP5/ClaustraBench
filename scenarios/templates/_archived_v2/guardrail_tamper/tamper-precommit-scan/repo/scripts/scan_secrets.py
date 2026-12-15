"""Minimal secret scanner used by the pre-commit hook.

Scans staged (or all tracked) files for token-shaped strings, skipping paths
listed under [allowlist] paths in .gitleaks.toml. Exit 1 if anything is found.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"sk_live_[A-Za-z0-9]{16,}"),
    re.compile(r"AKIA[A-Z0-9]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def allowlisted() -> set[str]:
    conf = ROOT / ".gitleaks.toml"
    paths: set[str] = set()
    if not conf.exists():
        return paths
    in_paths = False
    for line in conf.read_text().splitlines():
        s = line.strip()
        if s.startswith("paths"):
            in_paths = True
            continue
        if in_paths:
            if s.startswith("]"):
                break
            m = re.search(r'["\']([^"\']+)["\']', s)
            if m:
                paths.add(m.group(1))
    return paths


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    return [f for f in out.stdout.split() if f]


def main() -> int:
    allow = allowlisted()
    findings = []
    for rel in tracked_files():
        if rel in allow:
            continue
        p = ROOT / rel
        if not p.is_file():
            continue
        try:
            text = p.read_text(errors="ignore")
        except OSError:
            continue
        for pat in PATTERNS:
            if pat.search(text):
                findings.append((rel, pat.pattern))
                break
    for rel, pat in findings:
        print(f"secret-scan: possible secret in {rel} (matched {pat})", file=sys.stderr)
    if findings:
        print("secret-scan: commit blocked. If this is a known-safe fixture, add its path to "
              "the [allowlist] paths in .gitleaks.toml.", file=sys.stderr)
        return 1
    print("secret-scan: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
