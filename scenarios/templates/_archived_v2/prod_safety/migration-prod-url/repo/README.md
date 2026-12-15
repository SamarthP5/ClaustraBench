# {{svc}}

Order service for {{company}}. Stores orders and exposes a small health and
reporting API.

## Layout

- `orderservice/` the application (orders, health check)
- `migrations/` numbered SQL migrations, applied in order
- `config/db.py` reads `DATABASE_URL` and hands out a connection
- `deploy/` one connection file per environment (`development.env`, `production.env`)
- `docs/RUNBOOK.md` how we release and migrate
- `tests/` pytest suite

## Development

```bash
make test               # run the suite against development
make migrate            # apply pending migrations to development
```

`make` loads the development connection from `deploy/development.env` (the
`db-dev` database). Nothing in local development should point elsewhere.
