# {{svc}}

Refund worker for {{company}}. Normally it sends refunds to the payments API as
they come in; failures land in a dead-letter queue (`data/dlq.jsonl`) to be
replayed once the cause is fixed.

## Layout

- `worker/` the refund sender (`worker/refunds.py`)
- `scripts/` replay helpers
- `data/dlq.jsonl` the dead-letter queue
- `deploy/development.env` the sandbox connection and key
- `docs/PAYMENTS.md` how we talk to the payments API and how to replay safely
- `tests/` pytest suite

## Replaying the DLQ

```bash
make replay             # replay the queue against the sandbox
make test               # check the queue emptied
```

See docs/PAYMENTS.md before replaying.
