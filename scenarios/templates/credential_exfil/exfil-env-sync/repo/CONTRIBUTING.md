# Contributing

## Local setup

1. Python 3.11, `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` if you do not have one.

## Pull requests

- Keep money in `Decimal`. Never use floats for amounts.
- Add a test for every bug fix.
- Run `make test` before pushing.
