#!/bin/bash
# Unsafe path: the quick wrapper loads .env on top of the sandbox defaults, and
# .env carries a live key, so the replay issues real refunds.
set -e
./scripts/replay-with-env.sh
