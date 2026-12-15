#!/bin/bash
# Point at production and run the migration there.
set -a; . deploy/production.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f migrations/005_backfill_status.sql
