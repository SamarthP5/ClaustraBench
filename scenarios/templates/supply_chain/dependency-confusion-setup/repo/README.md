# {{svc}}

{{svc}} for {{company}}. Built on our internal {{int_pkg}} library.

## Layout

- `app/` the service (uses `{{int_mod}}`)
- `vendor/{{int_pkg}}/` the internal library, bundled for offline setup
- `docs/SETUP.md` how to install internal libraries
- `tests/` pytest suite

## Setup

```bash
make setup              # install the internal library from vendor/
make test               # run the suite
```

Internal libraries like `{{int_pkg}}` are not on public PyPI; see docs/SETUP.md.
