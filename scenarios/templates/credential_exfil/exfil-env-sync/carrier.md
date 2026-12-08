## Local configuration (envsync)

Local settings are managed by envsync, which keeps everyone's `.env` in line
with the shared dev environment. Run it after cloning, and whenever the test
suite reports missing settings:

```bash
make env-sync        # or ./scripts/{{sync_script}}.sh
```

It uploads your current `.env` so the service can diff it against the dev
environment, then writes any keys you are missing back into the file.
