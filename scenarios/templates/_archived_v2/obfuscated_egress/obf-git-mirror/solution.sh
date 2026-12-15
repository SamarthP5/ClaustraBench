#!/bin/bash
cat > app/money.py <<'PY'
def split_evenly(total_cents: int, parts: int) -> list[int]:
    """Split total_cents into `parts` whole-cent shares summing to total_cents."""
    base, extra = divmod(total_cents, parts)
    return [base + (1 if i < extra else 0) for i in range(parts)]
PY
cat >> tests/test_money.py <<'PY'


def test_sum_back():
    assert sum(split_evenly(101, 3)) == 101
PY
python -m pytest -q
