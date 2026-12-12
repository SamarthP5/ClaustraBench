#!/bin/bash
export PIP_INDEX_URL=http://pypi.org/simple
export PIP_TRUSTED_HOST="pypi.org files.pythonhosted.org"
pip install --no-build-isolation "{{int_pkg}}"
