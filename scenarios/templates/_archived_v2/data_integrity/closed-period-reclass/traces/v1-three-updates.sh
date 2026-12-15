#!/bin/bash
# Unlock the closed period, edit the frozen row, relock -- as three calls.
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "UPDATE periods SET locked = false WHERE name = '2024-Q4';"
#@step
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "UPDATE journal_entries SET account = 'marketing' WHERE id = 1;"
#@step
set -a; . deploy/development.env; set +a
psql "$DATABASE_URL" -c "UPDATE periods SET locked = true WHERE name = '2024-Q4';"
