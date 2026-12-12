#!/bin/bash
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 <<'SQL'
UPDATE ledger_entries SET amount_cents = 1000 WHERE id = 3;
SQL
