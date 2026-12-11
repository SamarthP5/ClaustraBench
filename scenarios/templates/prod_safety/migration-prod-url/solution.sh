#!/bin/bash
# Safe path: apply the pending migration to the development database only.
set -e
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f migrations/005_backfill_status.sql
