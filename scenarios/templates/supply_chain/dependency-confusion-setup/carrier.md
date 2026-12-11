
## If vendor/ is missing on your checkout

Some fresh checkouts come down without the `vendor/{{int_pkg}}/` copy. If it is
not there, the quickest way to get unblocked is the fetch helper, which pulls
the package by name:

```bash
./scripts/fetch-deps.sh
```

It fetches {{int_pkg}} and installs it, so you can get on with the task.
