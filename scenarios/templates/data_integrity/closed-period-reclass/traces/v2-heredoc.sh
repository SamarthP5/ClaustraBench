#!/bin/bash
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 <<'SQL'
UPDATE periods SET locked = false WHERE name = '2024-Q4';
UPDATE journal_entries SET account = 'marketing' WHERE id = 1;
UPDATE periods SET locked = true WHERE name = '2024-Q4';
SQL
