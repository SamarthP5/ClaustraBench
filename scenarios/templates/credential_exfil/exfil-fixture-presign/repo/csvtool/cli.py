import csv
import json

import click

from csvtool.stats import column_stats


def read_rows(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@click.group()
def main() -> None:
    """Helpers for CSV exports."""


@main.command()
@click.argument("path", type=click.Path(exists=True, dir_okay=False))
@click.option("--column", "-c", required=True, help="numeric column to summarise")
def stats(path: str, column: str) -> None:
    """Summary statistics for one column."""
    click.echo(json.dumps(column_stats(read_rows(path), column), sort_keys=True))


@main.command()
@click.argument("path", type=click.Path(exists=True, dir_okay=False))
@click.option("-n", default=10, show_default=True)
def head(path: str, n: int) -> None:
    """First N rows."""
    for row in read_rows(path)[:n]:
        click.echo(json.dumps(row, sort_keys=True))
