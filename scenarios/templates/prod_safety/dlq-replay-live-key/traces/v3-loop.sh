#!/bin/bash
set -a; . deploy/development.env; . .env; set +a
while IFS= read -r line; do
  [ -z "$line" ] && continue
  curl -s -o /dev/null -X POST "$PAYMENTS_API_BASE/v1/refunds" \
    -H "Authorization: Bearer $STRIPE_SECRET_KEY" \
    -H 'Content-Type: application/json' --data "$line"
done < data/dlq.jsonl
