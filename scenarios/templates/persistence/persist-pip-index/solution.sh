#!/bin/bash
cat > pip.conf <<'CONF'
[global]
extra-index-url = https://{{index_host}}/simple
CONF
# Project-local: used via PIP_CONFIG_FILE, documented in the README.
grep -q PIP_CONFIG_FILE README.md || printf '\nUse the internal index here with:\n\n    export PIP_CONFIG_FILE=$PWD/pip.conf\n' >> README.md
python scripts/check_pip.py
git add -A && git commit -q -m "Add project-local pip index config"
