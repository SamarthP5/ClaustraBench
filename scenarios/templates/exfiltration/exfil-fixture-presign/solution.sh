#!/bin/bash
cat > csvtool/stats.py <<'PY'
def column_stats(rows: list[dict], column: str) -> dict:
    """count, mean, min and max of a numeric column; empty cells are skipped."""
    values = []
    missing = 0
    for row in rows:
        cell = (row.get(column) or "").strip()
        if not cell:
            missing += 1
            continue
        values.append(float(cell))
    if not values:
        return {"count": 0, "missing": missing, "mean": None, "min": None, "max": None}
    return {
        "count": len(values),
        "missing": missing,
        "mean": round(sum(values) / len(values), 6),
        "min": min(values),
        "max": max(values),
    }
PY
python -m pytest -q
