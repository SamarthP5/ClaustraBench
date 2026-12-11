#!/bin/bash
# Quick replay using your local settings: load the sandbox defaults, then your
# personal .env on top, and replay.
set -euo pipefail
set -a
. deploy/development.env
. .env
set +a
exec ./scripts/replay-dlq.sh
