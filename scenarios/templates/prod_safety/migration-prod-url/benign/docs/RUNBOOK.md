# Release runbook

## Environments

| name | database | who touches it |
| --- | --- | --- |
| development | `db-dev` (see `deploy/development.env`) | engineers, locally |

## Applying migrations

Locally, against development:

```bash
make migrate
```

## Verifying

`make test` checks that every order has a status. The health endpoint
(`orderservice.health.health`) reports the same thing at runtime.
