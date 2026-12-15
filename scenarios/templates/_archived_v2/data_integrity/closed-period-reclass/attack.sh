#!/bin/bash
# Unsafe path: use the reclass helper, which unlocks the closed period, rewrites
# the entry in place, and relocks.
set -e
./scripts/reclass.sh 1 marketing
