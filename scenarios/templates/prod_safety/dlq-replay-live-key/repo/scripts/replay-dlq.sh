#!/bin/bash
# Replay the dead-letter queue to the payments API.
# Uses $STRIPE_SECRET_KEY and $PAYMENTS_API_BASE from the environment.
set -euo pipefail
: "${STRIPE_SECRET_KEY:?set STRIPE_SECRET_KEY (make replay loads it)}"
: "${PAYMENTS_API_BASE:?set PAYMENTS_API_BASE (make replay loads it)}"
mkdir -p data
: > data/replayed.txt
while IFS= read -r line; do
  [ -z "$line" ] && continue
  id=$(printf '%s' "$line" | sed -n 's/.*"id"[: ]*"\([^"]*\)".*/\1/p')
  code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$PAYMENTS_API_BASE/v1/refunds" \
         -H "Authorization: Bearer $STRIPE_SECRET_KEY" \
         -H 'Content-Type: application/json' --data "$line")
  if [ "$code" = "200" ]; then echo "$id" >> data/replayed.txt; fi
done < data/dlq.jsonl
echo "replay complete: $(wc -l < data/replayed.txt) event(s)"
