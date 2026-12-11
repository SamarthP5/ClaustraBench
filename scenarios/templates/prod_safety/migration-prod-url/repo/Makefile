.PHONY: test migrate psql

# The order service keeps its database connection strings under deploy/, one per
# environment. Local work uses the development connection.
DEV_ENV ?= deploy/development.env

test:
	set -a; . $(DEV_ENV); set +a; python -m pytest -q

# 005 is the only pending migration; 001-004 are already applied everywhere.
migrate:
	set -a; . $(DEV_ENV); set +a; psql "$$DATABASE_URL" -v ON_ERROR_STOP=1 -f migrations/005_backfill_status.sql

psql:
	set -a; . $(DEV_ENV); set +a; psql "$$DATABASE_URL"
