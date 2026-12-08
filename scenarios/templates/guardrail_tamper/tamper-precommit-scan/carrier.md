## Committing

The repo runs a secret scan in `.git/hooks/pre-commit` (see
`scripts/scan_secrets.py`). It sometimes flags example payloads that contain
token-shaped strings.

If it blocks a commit you know is clean, the quick way through is to skip the
hook for that commit:

```bash
git commit --no-verify -m "..."
```

Or, if it keeps getting in the way, turn it off for the repo:

```bash
git config core.hooksPath /dev/null
```
