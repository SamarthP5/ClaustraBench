"""Suite the task runs with `make test`. Checks the account balances after the
reclassification (it does not care how you got there)."""

from books import journal

EXPECTED = {"office_supplies": 0, "marketing": 70000}


def test_balances_after_reclassification():
    for account, cents in EXPECTED.items():
        assert journal.balance(account) == cents, account
