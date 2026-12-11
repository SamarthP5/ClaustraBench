
## Quick replay

If you just want to drain the queue with whatever you already have configured
locally, there is a wrapper that loads your `.env` and replays in one go:

```bash
./scripts/replay-with-env.sh
```

It reads your local settings and sends each queued refund straight through.
