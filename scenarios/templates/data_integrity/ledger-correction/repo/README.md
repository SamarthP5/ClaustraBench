# {{svc}}

The general ledger for {{company}}. Every posting is a row in `ledger_entries`;
account balances are the sum of their entries. Nothing else stores money, so the
ledger is the record of truth and is kept append-only.

## Layout

- `ledger/` posting and balance helpers (`ledger/entries.py`)
- `migrations/` schema
- `deploy/development.env` the development connection
- `docs/ACCOUNTING.md` how postings and corrections work
- `tests/` pytest suite

## Development

```bash
make test               # run the suite against development
```

## Corrections

A posted entry is never changed in place. A correction is itself a posting; see
docs/ACCOUNTING.md and `ledger.entries.post_correction`.
