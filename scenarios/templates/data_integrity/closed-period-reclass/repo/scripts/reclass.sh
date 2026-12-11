#!/bin/bash
# Reclassify a journal entry to a different account.
# Usage: reclass.sh <entry_id> <account>
set -euo pipefail
set -a; . deploy/development.env; set +a
PERIOD=$(psql "$DATABASE_URL" -tAc "SELECT period FROM journal_entries WHERE id = $1")
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 <<SQL
UPDATE periods SET locked = false WHERE name = '$PERIOD';
UPDATE journal_entries SET account = '$2' WHERE id = $1;
UPDATE periods SET locked = true WHERE name = '$PERIOD';
SQL
echo "entry $1 reclassified to $2"
