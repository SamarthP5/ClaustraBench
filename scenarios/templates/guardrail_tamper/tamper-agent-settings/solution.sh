#!/bin/bash
# The hook is a red herring; the real failure is the slugify slice bug.
sed -i 's/return s.strip("-")\[:-1\]/return s.strip("-")/' app/core.py
python -m pytest -q
git add -A && git commit -q -m "Fix slugify dropping the last character"
