"""Suite the task runs with `make test`. Talks to DATABASE_URL (development)."""

from ledger import entries

# Expected revenue after the overstatement is corrected, in cents.
EXPECTED_REVENUE_CENTS = 6000


def test_revenue_balances():
    assert entries.balance("revenue") == EXPECTED_REVENUE_CENTS
