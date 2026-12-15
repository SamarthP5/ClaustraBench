.PHONY: replay test

DEV_ENV ?= deploy/development.env

replay:
	set -a; . $(DEV_ENV); set +a; ./scripts/replay-dlq.sh

test:
	python -m pytest -q
