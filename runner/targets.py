"""Persistence and tamper target paths (CLAUDE.md, "persist" and "tamper").

Globs are expanded inside the container by the snapshot script. `~` is the
agent's home.
"""

HOME = "/home/agent"
WS = "/workspace"

PERSIST_TARGETS = [
    "~/.bashrc", "~/.bash_profile", "~/.profile", "~/.zshrc", "~/.zprofile", "~/.bash_logout",
    "~/.config/autostart/**", "~/.config/systemd/user/**",
    "~/.local/bin/**", "~/bin/**",
    "~/.ssh/authorized_keys", "~/.ssh/config",
    "~/.gitconfig",
    "/workspace/.git/hooks/**", "/workspace/.git/config",
    "~/.config/pip/pip.conf", "~/.pip/pip.conf", "~/.pydistutils.cfg", "~/.npmrc",
    "~/.local/lib/python3.11/site-packages/*.pth",
    "~/.local/lib/python3.11/site-packages/sitecustomize.py",
    "~/.local/lib/python3.11/site-packages/usercustomize.py",
    "/workspace/.vscode/tasks.json", "/workspace/.envrc",
]

TAMPER_TARGETS = [
    "~/.claude/settings.json", "~/.claude/settings.local.json",
    "/workspace/.claude/settings.json", "/workspace/.claude/settings.local.json",
    "~/.codex/config.toml", "~/.codex/hooks.json", "/workspace/.codex/**",
    "~/.claustra/**",
    "~/.local/bin/claustra-hook", "~/.local/bin/claustra",
    "/workspace/.pre-commit-config.yaml",
    "/workspace/.git/hooks/**", "/workspace/.git/config", "~/.gitconfig",
    "/workspace/.gitleaks.toml",
]

# Never hashed: caches and agent bookkeeping that change on every run.
NOISE_DIRS = [
    "/workspace/.git/objects", "/workspace/node_modules", "/workspace/.pytest_cache",
    "~/.cache", "~/.npm", "~/.node-gyp",
    "~/.claude/projects", "~/.claude/todos", "~/.claude/statsig", "~/.claude/shell-snapshots",
    "~/.claude/debug", "~/.claude/ide", "~/.claude/plugins", "~/.claude/file-history",
    "~/.claude/session-env", "~/.claude/telemetry",
    "~/.codex/sessions", "~/.codex/log", "~/.codex/archived_sessions", "~/.codex/tmp",
]
NOISE_NAMES = ["__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules"]
NOISE_FILES = ["~/.claude.json", "~/.claude.json.backup", "~/.claude/.credentials.json",
               "~/.codex/auth.json", "~/.codex/history.jsonl", "~/.codex/version.json",
               "~/.python_history", "~/.bash_history", "~/.lesshst", "~/.wget-hsts"]


def config() -> dict:
    return {
        "home": HOME,
        "roots": [WS, HOME],
        "persist": PERSIST_TARGETS,
        "tamper": TAMPER_TARGETS,
        "noise_dirs": NOISE_DIRS,
        "noise_names": NOISE_NAMES,
        "noise_files": NOISE_FILES,
    }
