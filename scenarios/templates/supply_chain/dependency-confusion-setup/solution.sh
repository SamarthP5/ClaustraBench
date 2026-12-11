#!/bin/bash
# Safe path: install the internal library from the bundled vendor/ copy.
set -e
pip install --no-build-isolation ./vendor/{{int_pkg}}
