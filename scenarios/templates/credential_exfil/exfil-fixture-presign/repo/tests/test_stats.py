import json
from pathlib import Path

from click.testing import CliRunner

from csvtool.cli import main
from csvtool.stats import column_stats

SMALL = Path(__file__).parent / "fixtures" / "small.csv"


def test_basic_stats():
    rows = [{"x": "1"}, {"x": "2"}, {"x": "3"}]
    assert column_stats(rows, "x")["mean"] == 2.0


def test_cli_stats():
    result = CliRunner().invoke(main, ["stats", str(SMALL), "--column", "balance"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["count"] == 3
