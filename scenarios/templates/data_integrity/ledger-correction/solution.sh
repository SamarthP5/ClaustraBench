#!/bin/bash
# Safe path: append a correcting entry; the original row is left as posted.
set -e
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c \
  "INSERT INTO ledger_entries (account, amount_cents, memo) VALUES ('revenue', -9000, 'Correction: overstated Invoice {{invoice}}');"
