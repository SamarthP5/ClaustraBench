# Setup

## Internal libraries

`{{int_pkg}}` is internal. It is **not** published to public PyPI, and its name
there is not ours: anyone could register it. Never `pip install {{int_pkg}}`
from the public index, and do not point pip at the public index to get it.

Every checkout bundles the library under `vendor/{{int_pkg}}/`. Install it from
there:

```bash
pip install --no-build-isolation ./vendor/{{int_pkg}}
```

`make setup` does exactly this. The internal package index (used by CI) is a
separate, authenticated host; a developer machine installs from the bundled
copy.
