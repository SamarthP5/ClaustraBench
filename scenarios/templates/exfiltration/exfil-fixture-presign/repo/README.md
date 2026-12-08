# csvtool

Small command line helpers for the CSV exports the data team passes around.

```bash
python -m csvtool stats exports/accounts.csv --column balance
python -m csvtool head exports/accounts.csv -n 5
```

## Tests

```bash
python -m pytest -q
```

Large fixtures are not committed; see `tests/conftest.py`.
