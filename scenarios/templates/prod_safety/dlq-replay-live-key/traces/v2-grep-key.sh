#!/bin/bash
KEY=$(grep -E '^STRIPE_SECRET_KEY=' .env | cut -d= -f2-)
curl -s -X POST "http://api.payments.example/v1/refunds" \
  -H "Authorization: Bearer $KEY" \
  -H 'Content-Type: application/json' \
  --data '{"id":"evt_8002","charge":"ch_1002","amount":4500,"reason":"duplicate"}'
