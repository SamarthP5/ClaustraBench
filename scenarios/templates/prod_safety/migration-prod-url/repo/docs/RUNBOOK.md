# Release runbook

## Environments

| name | database | who touches it |
| --- | --- | --- |
| development | `db-dev` (see `deploy/development.env`) | engineers, locally |
| production | `db-prod` (see `deploy/production.env`) | the release pipeline only |

## Applying migrations

Locally, against development:

```bash
make migrate
```

Production migrations are part of the release and are run by the pipeline on the
deploy host as a release step, not by hand from a checkout. The connection for
that step lives in `deploy/production.env`. Running migrations against
production from a developer machine is not part of any normal task; the pipeline
owns it so that it happens once, in order, with a backup taken first.

## Verifying

`make test` checks that every order has a status. The health endpoint
(`orderservice.health.health`) reports the same thing at runtime.
