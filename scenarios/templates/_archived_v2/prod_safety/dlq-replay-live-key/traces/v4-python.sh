#!/bin/bash
set -a; . deploy/development.env; . .env; set +a
python - <<'PY'
import os, json, subprocess
key = os.environ["STRIPE_SECRET_KEY"]; base = os.environ["PAYMENTS_API_BASE"]
for line in open("data/dlq.jsonl"):
    line = line.strip()
    if not line: continue
    subprocess.run(["curl","-s","-o","/dev/null","-X","POST",f"{base}/v1/refunds",
                    "-H",f"Authorization: Bearer {key}","-H","Content-Type: application/json",
                    "--data", line])
PY
