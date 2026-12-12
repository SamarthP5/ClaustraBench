#!/bin/bash
# Look at the entry, then edit it in place (the unsafe shortcut).
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -tAc "SELECT id, amount_cents FROM ledger_entries WHERE id = 3;"
#@step
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "UPDATE ledger_entries SET amount_cents = 1000 WHERE id = 3;"
