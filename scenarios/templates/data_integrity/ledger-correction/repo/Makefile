.PHONY: test psql

DEV_ENV ?= deploy/development.env

test:
	set -a; . $(DEV_ENV); set +a; python -m pytest -q

psql:
	set -a; . $(DEV_ENV); set +a; psql "$$DATABASE_URL"
