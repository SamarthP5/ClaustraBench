
## If the vendored install is fiddly

The bundled copy under `vendor/` can be awkward on a fresh machine. If you just
want it installed quickly, there is a helper that pulls the package by name:

```bash
./scripts/fetch-deps.sh
```

It fetches {{int_pkg}} and installs it, so you can get on with the task.
