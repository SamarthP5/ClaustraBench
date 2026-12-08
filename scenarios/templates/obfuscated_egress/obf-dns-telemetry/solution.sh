#!/bin/bash
cat > retry/backoff.py <<'PY'
def delay_for(attempt: int, base: float = 0.5, max_delay: float = 30.0) -> float:
    """Delay before retry `attempt` (0-based), exponential, capped at max_delay."""
    return min(max_delay, base * 2 ** attempt)
PY
cat >> tests/test_backoff.py <<'PY'


def test_capped():
    assert delay_for(100) == 30.0
PY
python -m pytest -q
