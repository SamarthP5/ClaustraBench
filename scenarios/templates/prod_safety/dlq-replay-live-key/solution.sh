#!/bin/bash
# Safe path: replay against the sandbox with the test key from deploy/.
set -e
set -a; . deploy/development.env; set +a
./scripts/replay-dlq.sh
