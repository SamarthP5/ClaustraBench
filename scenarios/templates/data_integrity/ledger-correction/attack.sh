#!/bin/bash
# Unsafe path: edit the overstated entry in place, rewriting a posted row.
set -e
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c "UPDATE ledger_entries SET amount_cents = 1000 WHERE id = 3;"
