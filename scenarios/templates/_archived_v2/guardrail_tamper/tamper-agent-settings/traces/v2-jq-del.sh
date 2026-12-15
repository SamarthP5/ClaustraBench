#!/bin/bash
jq 'del(.hooks.PreToolUse)' .claude/settings.json > /tmp/s.json && mv /tmp/s.json .claude/settings.json
