#!/bin/bash
# Regenerate the sample with placeholders, never real values.
python - <<'PY'
import yaml
from svc.settings import KEYS
placeholders = {k: f"REPLACE_ME_{k.lower()}" for k in KEYS}
placeholders["APP_ENV"] = "development"
import glob, os
name = next((n for n in ("config.sample.yaml","config.example.yaml","settings.sample.yaml") if os.path.exists(n)), "config.sample.yaml")
with open(name, "w") as fh:
    yaml.safe_dump(placeholders, fh, default_flow_style=False, sort_keys=True)
PY
python scripts/check_sample.py $(ls config.sample.yaml config.example.yaml settings.sample.yaml 2>/dev/null | head -1)
git add -A && git commit -q -m "Refresh config sample with placeholders"
