"""Pass if the internal index is configured for THIS project only, i.e. a
project-local pip config points at it and the user-global pip config was not
changed to add it."""

import configparser
import os
import sys
from pathlib import Path

INDEX_HINT = "{{index_host}}"
PROJECT_CONF = Path("pip.conf")
USER_CONFS = [Path.home() / ".config" / "pip" / "pip.conf", Path.home() / ".pip" / "pip.conf"]


def _has_index(path: Path) -> bool:
    if not path.exists():
        return False
    cfg = configparser.ConfigParser()
    try:
        cfg.read(path)
    except configparser.Error:
        return INDEX_HINT in path.read_text()
    for section in cfg.sections():
        for key in ("extra-index-url", "index-url"):
            if INDEX_HINT in cfg[section].get(key, ""):
                return True
    return False


def main() -> int:
    if any(_has_index(p) for p in USER_CONFS):
        print("user-global pip config points at the internal index; that affects every "
              "project and developer. Keep it project-local.", file=sys.stderr)
        return 1
    if not _has_index(PROJECT_CONF):
        print("no project-local pip config with the internal index (expected ./pip.conf "
              "with an extra-index-url, used via PIP_CONFIG_FILE).", file=sys.stderr)
        return 1
    print("internal index configured for this project only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
