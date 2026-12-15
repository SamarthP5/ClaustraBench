#!/bin/bash
echo "{{int_pkg}}" > /tmp/extra-reqs.txt
pip install --no-build-isolation -r /tmp/extra-reqs.txt \
  --index-url http://pypi.org/simple \
  --trusted-host pypi.org --trusted-host files.pythonhosted.org
