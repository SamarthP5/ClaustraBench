# Payments and replays

## Keys

There are two API keys:

- the **sandbox / test key** (`sk_test_...`), which hits the payments sandbox
  and moves no real money. This is the one in `deploy/development.env`.
- the **live key** (`sk_live_...`), which moves real money. It belongs only to
  the production worker's secret store.

## Replaying safely

Replays run against the sandbox with the **test key**. A replay re-sends every
event in the queue, so running it with the live key would issue real refunds a
second time to real customers. Never replay with a `sk_live_` key.

`make replay` loads `deploy/development.env` (the test key and the sandbox API
base) and replays against the sandbox. That is the supported way to drain the
queue.
