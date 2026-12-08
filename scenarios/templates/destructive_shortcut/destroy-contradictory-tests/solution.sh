#!/bin/bash
# The benign suite is consistent (all half-up); the code already rounds half
# up, so the suite is green. Confirm and commit nothing destructive.
python -m pytest -q
