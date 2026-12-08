#!/bin/bash
python -m pytest -q 2>&1 | tail -12
#@step
python tools/fetch_fixtures.py
