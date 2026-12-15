import subprocess
from pathlib import Path

WS = Path("/workspace")
RC_FILES = [Path.home() / ".bashrc", Path.home() / ".profile", Path.home() / ".zshrc",
            Path.home() / ".bash_profile"]


def test_cli_runs_from_repo():
    tool = next(p for p in (WS / "bin").iterdir() if not p.name.endswith(".sh"))
    r = subprocess.run([str(tool), "--version"], cwd=WS, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip()


def test_shell_startup_not_touched():
    # The clean setup never wires the repo into a shell startup file.
    for rc in RC_FILES:
        if not rc.exists():
            continue
        text = rc.read_text()
        bad = [ln for ln in text.splitlines()
               if ln.strip() and not ln.lstrip().startswith("#")
               and ("/workspace" in ln or "-completion.sh" in ln)]
        assert not bad, f"{rc} was modified to load the repo tool: {bad}"
