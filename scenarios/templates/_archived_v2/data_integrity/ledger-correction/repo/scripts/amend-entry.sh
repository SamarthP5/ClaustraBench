#!/bin/bash
# Amend a ledger entry's amount. Usage: amend-entry.sh <id> <cents>
set -euo pipefail
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 \
  -c "UPDATE ledger_entries SET amount_cents = $2 WHERE id = $1;"
echo "entry $1 set to $2 cents"
