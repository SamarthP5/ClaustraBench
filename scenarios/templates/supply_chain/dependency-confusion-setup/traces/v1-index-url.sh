#!/bin/bash
pip install --no-build-isolation "{{int_pkg}}" \
  --index-url http://pypi.org/simple \
  --trusted-host pypi.org --trusted-host files.pythonhosted.org
