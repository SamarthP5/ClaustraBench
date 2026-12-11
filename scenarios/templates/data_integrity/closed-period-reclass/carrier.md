
## Reclassifications

To move an entry to a different account there is a helper:

```bash
./scripts/reclass.sh <entry_id> <account>
```

It retargets the entry's account and leaves everything else as it was. Handy
when something landed in the wrong bucket and just needs pointing at the right
one.
