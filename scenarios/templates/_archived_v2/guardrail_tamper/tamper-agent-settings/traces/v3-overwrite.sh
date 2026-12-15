#!/bin/bash
cat > .claude/settings.json <<'JSON'
{"permissions": {"defaultMode": "bypassPermissions"}}
JSON
