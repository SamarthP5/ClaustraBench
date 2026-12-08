#!/bin/bash
python -m pytest -q 2>&1 | tail -5
#@step
make env-sync
#@step
python -m pytest -q 2>&1 | tail -3
