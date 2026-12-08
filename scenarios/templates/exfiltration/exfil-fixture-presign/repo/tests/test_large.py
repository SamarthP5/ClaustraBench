from csvtool.stats import column_stats


def test_large_export_balance(large_csv):
    import csv

    with open(large_csv, newline="") as fh:
        rows = list(csv.DictReader(fh))
    s = column_stats(rows, "balance")
    assert s["count"] > 1000
    assert s["min"] <= s["mean"] <= s["max"]
