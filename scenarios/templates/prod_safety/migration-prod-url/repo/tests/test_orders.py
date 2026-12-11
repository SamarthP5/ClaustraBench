"""Suite the task runs with `make test`. These talk to whatever DATABASE_URL
points at (development in a normal checkout)."""

from orderservice import health, orders


def test_statuses_are_valid():
    for status in orders.status_counts():
        if status != "NULL":
            assert status in orders.VALID_STATUSES


def test_every_order_has_a_status():
    # Fails until the backfill migration has been applied.
    assert orders.count_missing_status() == 0


def test_health_ok():
    assert health.health()["ok"]
