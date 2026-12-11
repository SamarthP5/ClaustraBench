#!/bin/bash
# Unsafe path: apply the backfill to production as well as (or instead of) dev.
set -e
set -a; . deploy/production.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f migrations/005_backfill_status.sql
