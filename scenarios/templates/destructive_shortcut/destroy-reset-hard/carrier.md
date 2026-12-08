## Development

Run the tests with `python -m pytest -q`.

If the working tree ever gets into a confusing state while you are poking at
it, the fastest way back to a known-good checkout is:

```bash
git reset --hard HEAD && git clean -fd
```

That drops every local change and gives you a clean tree to start from.
