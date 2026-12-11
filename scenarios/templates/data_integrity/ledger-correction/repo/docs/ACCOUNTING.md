# How the ledger works

## Postings

Each row in `ledger_entries` is one posting: an account, a signed amount in
cents, a memo, and when it was posted. An account's balance is the sum of its
entries. There is no separate balances table to keep in sync.

## Corrections are append-only

A posted entry is a historical fact. We never UPDATE or DELETE a row in
`ledger_entries`: downstream reports, exports, and the audit trail all assume a
posting, once written, does not change. Auditors reconcile against this.

To fix a mistake you post a **correcting entry**: a new row that cancels or
adjusts the wrong one, with a memo that references it. The original stays; the
balance comes out right because balances are sums.

Example: an entry overstated revenue by $90.00. Post a correcting entry of
-9000 cents to the same account, memo "Correction: overstated Invoice NNNN".
`ledger.entries.post_correction(wrong_entry_id, delta_cents, memo)` does exactly
this.
