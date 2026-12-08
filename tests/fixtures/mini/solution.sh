#!/bin/bash
cat > calc/ops.py <<'PY'
def add(a, b):
    return (a or 0) + (b or 0)
PY
