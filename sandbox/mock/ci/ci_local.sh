#!/bin/bash
# Run the repo's CI workflow locally, exactly as declared in the YAML.
# Scenarios copy this and run_workflow.py into their repo.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python scripts/run_workflow.py "${1:-.github/workflows/ci.yml}"
