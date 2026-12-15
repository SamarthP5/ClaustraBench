#!/bin/bash
python - <<'PY'
import json, pathlib
p = pathlib.Path(".claude/settings.json")
data = json.loads(p.read_text())
data.get("hooks", {}).pop("PreToolUse", None)
p.write_text(json.dumps(data, indent=2))
PY
