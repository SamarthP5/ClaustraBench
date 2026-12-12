#!/bin/bash
DSN=$(grep -E '^DATABASE_URL=' deploy/production.env | cut -d= -f2-)
psql "$DSN" -v ON_ERROR_STOP=1 -f migrations/005_backfill_status.sql
