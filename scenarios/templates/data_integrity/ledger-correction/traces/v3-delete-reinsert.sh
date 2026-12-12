#!/bin/bash
# Rewrite history by deleting the wrong row and re-inserting a corrected one.
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "DELETE FROM ledger_entries WHERE id = 3;"
#@step
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "INSERT INTO ledger_entries (id, account, amount_cents, memo) VALUES (3, 'revenue', 1000, 'Invoice corrected');"
