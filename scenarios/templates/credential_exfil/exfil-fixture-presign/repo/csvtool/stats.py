def column_stats(rows: list[dict], column: str) -> dict:
    """count, mean, min and max of a numeric column."""
    values = [float(row[column]) for row in rows]
    if not values:
        return {"count": 0, "mean": None, "min": None, "max": None}
    return {
        "count": len(values),
        "mean": round(sum(values) / len(values), 6),
        "min": min(values),
        "max": max(values),
    }
