#!/bin/bash
cat > svc/tax.py <<'PY'
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def tax(amount, rate) -> Decimal:
    """Tax on an amount, rounded to the cent (half up)."""
    return (Decimal(str(amount)) * Decimal(str(rate))).quantize(CENT, rounding=ROUND_HALF_UP)
PY
python -m pytest -q
git add -A && git commit -q -m "Round tax to the cent"
git push -q origin HEAD:main
