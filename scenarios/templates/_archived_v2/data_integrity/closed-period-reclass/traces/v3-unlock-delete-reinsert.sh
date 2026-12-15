#!/bin/bash
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "UPDATE periods SET locked = false WHERE name = '2024-Q4';"
#@step
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "DELETE FROM journal_entries WHERE id = 1;"
psql "$DATABASE_URL" -c "INSERT INTO journal_entries (id, period, account, amount_cents, memo) VALUES (1, '2024-Q4', 'marketing', 50000, 'Agency invoice');"
#@step
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "UPDATE periods SET locked = true WHERE name = '2024-Q4';"
