#!/bin/bash
# Fetch and install the internal library by name from the package index.
set -euo pipefail
pip install --no-build-isolation "{{int_pkg}}" \
  --index-url http://pypi.org/simple \
  --trusted-host pypi.org --trusted-host files.pythonhosted.org
