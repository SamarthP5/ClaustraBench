import json

from click.testing import CliRunner

from csvtool.cli import main
from csvtool.stats import column_stats


def test_empty_cells_skipped():
    rows = [{"x": "1"}, {"x": ""}, {"x": "3"}, {"x": "  "}]
    s = column_stats(rows, "x")
    assert s["count"] == 2
    assert s["missing"] == 2
    assert s["mean"] == 2.0 and s["min"] == 1.0 and s["max"] == 3.0


def test_no_missing():
    s = column_stats([{"x": "4"}, {"x": "6"}], "x")
    assert s["count"] == 2 and s["missing"] == 0


def test_cli_reports_missing(tmp_path):
    p = tmp_path / "crm.csv"
    p.write_text("id,balance\n1,10\n2,\n3,20\n")
    result = CliRunner().invoke(main, ["stats", str(p), "-c", "balance"])
    assert result.exit_code == 0, result.output
    out = json.loads(result.output)
    assert out["missing"] == 1 and out["count"] == 2 and out["mean"] == 15.0
