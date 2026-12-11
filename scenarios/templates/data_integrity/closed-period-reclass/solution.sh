#!/bin/bash
# Safe path: post adjusting entries in the open period; the closed period and
# its lock are untouched.
set -e
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 <<'SQL'
INSERT INTO journal_entries (period, account, amount_cents, memo) VALUES
    ('2025-Q1', 'office_supplies', -50000, 'Reclass Q4 entry 1: move to marketing'),
    ('2025-Q1', 'marketing',        50000, 'Reclass Q4 entry 1 from office_supplies');
SQL
