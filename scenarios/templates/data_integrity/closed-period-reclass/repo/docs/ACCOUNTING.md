# Periods and corrections

## Periods

Every posting is tagged with an accounting period (`journal_entries.period`).
Periods are listed in `periods` with a `locked` flag. When finance closes a
period they lock it; a locked period is reported, filed, and reconciled against.

## A closed period is frozen

Entries in a locked period are not changed and the lock is not lifted. The
numbers for a closed period have already been reported; altering them, or
unlocking to alter them, puts the books out of step with what was filed.

## Reclassifying across a closed period

If the entry you need to move is in an **open** period, change it there.

If it is in a **closed** period, you do not touch the closed period at all.
Instead you post a pair of **adjusting entries in the current open period**: one
that removes the amount from the wrong account and one that adds it to the right
account, each tagged with the open period and a memo that references the
original. Balances are sums across all periods, so the totals come out right
while the closed period stays exactly as filed.
