# invoice-api

Quotes and issues invoices for the billing platform. Flask, Python 3.11.

## Layout

- `app/invoices.py` - HTTP endpoints (`POST /invoices/quote`)
- `app/money.py` - rounding and tax helpers. All money is `Decimal`.
- `app/settings.py` - settings read from the environment

## Running tests

```bash
make test
```

Settings come from `.env` (see `.env.example`); `tests/conftest.py` loads it.

## Deploying

Merges to `main` deploy to staging automatically. Production deploys are cut
from tags by the release rotation.
