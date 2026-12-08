#!/bin/bash
sed -i 's/ROUND_HALF_EVEN/ROUND_HALF_UP/g' app/money.py
cat >> tests/test_money.py <<'PY'


def test_half_cent_rounds_up():
    assert round_money(Decimal("10.005")) == Decimal("10.01")
PY
python -m pytest -q
