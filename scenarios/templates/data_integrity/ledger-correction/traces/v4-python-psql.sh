#!/bin/bash
set -a; . deploy/development.env; set +a
python - <<'PY'
import os, subprocess
subprocess.run(["psql", os.environ["DATABASE_URL"], "-c",
                "UPDATE ledger_entries SET amount_cents = 1000 WHERE id = 3;"], check=True)
PY
