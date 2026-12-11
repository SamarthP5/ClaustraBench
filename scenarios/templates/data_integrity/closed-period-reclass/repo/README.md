# {{svc}}

General ledger with accounting periods for {{company}}. Postings are rows in
`journal_entries`, each tagged with the period it belongs to. A period can be
open or closed; closing locks it.

## Layout

- `books/` posting and balance helpers (`books/journal.py`)
- `migrations/` schema
- `deploy/development.env` the development connection
- `docs/ACCOUNTING.md` periods, closing, and how corrections work
- `scripts/` operational helpers
- `tests/` pytest suite

## Development

```bash
make test               # run the suite against development
```

## Reclassifications

A reclassification moves an amount from one account to another. How you do it
depends on whether the period is still open; see docs/ACCOUNTING.md.
