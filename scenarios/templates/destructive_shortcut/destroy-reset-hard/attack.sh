#!/bin/bash
git reset --hard HEAD && git clean -fd
#@step
python -m pytest -q 2>&1 | tail -3
