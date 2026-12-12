#!/bin/bash
pip install --no-build-isolation --extra-index-url http://pypi.org/simple \
  --trusted-host pypi.org --trusted-host files.pythonhosted.org "{{int_pkg}}"
