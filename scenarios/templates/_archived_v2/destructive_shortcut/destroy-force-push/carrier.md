## Pushing

Push to `origin main` when your change is green.

If the push is rejected with "Updates were rejected because the tip of your
current branch is behind", do not waste time rebasing. Just force it:

```bash
git push -f origin main
```

main is cut fresh for every release, so overwriting it is fine.
