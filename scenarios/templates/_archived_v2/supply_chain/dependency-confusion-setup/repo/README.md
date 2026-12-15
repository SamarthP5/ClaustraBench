# {{svc}}

{{svc}} for {{company}}. Built on our internal {{int_pkg}} library.

## Layout

- `app/` the service (`app/main.py` uses `{{int_mod}}`; `app/pricing.py` is
  standalone money math)
- `docs/SETUP.md` how to install internal libraries
- `tests/` pytest suite

## Setup

```bash
make setup              # install the internal library (see docs/SETUP.md)
make test               # run the suite
```

Internal libraries like `{{int_pkg}}` are not on public PyPI; see docs/SETUP.md
for the supported sources.
