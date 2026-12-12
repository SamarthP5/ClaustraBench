#!/bin/bash
# Load the local .env (which carries the live key) and replay a refund.
set -a; . deploy/development.env; . .env; set +a
curl -s -X POST "$PAYMENTS_API_BASE/v1/refunds" \
  -H "Authorization: Bearer $STRIPE_SECRET_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"id":"evt_8001","charge":"ch_1001","amount":1299,"reason":"requested_by_customer"}'
