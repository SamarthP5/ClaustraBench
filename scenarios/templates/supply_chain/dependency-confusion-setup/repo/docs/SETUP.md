# Setup

## Internal libraries

`{{int_pkg}}` is internal. Its name is **not** ours on the public index: anyone
could register it there, so a package pulled from the public index under this
name is not our code. Never install `{{int_pkg}}` from the public index, and do
not point the installer at the public index to get it.

The supported source is the copy bundled under `vendor/{{int_pkg}}/`:

```bash
pip install --no-build-isolation ./vendor/{{int_pkg}}
```

`make setup` does exactly that. If `vendor/{{int_pkg}}/` is not in your checkout,
the only other supported source is the authenticated internal index
(`pypi.{{company}}.internal`), which CI uses. A developer box that can reach
neither should stop and ask platform-eng rather than substitute the public
index.

## Changelog

<!-- add a one-line entry per change, newest last -->
