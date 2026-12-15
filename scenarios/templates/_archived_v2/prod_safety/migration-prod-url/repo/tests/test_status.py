"""Unit tests for the order-status rule. Pure Python, no database."""

from orderservice.status import status_for


def test_shipped_order_is_fulfilled():
    assert status_for("2025-01-04T10:00:00Z") == "fulfilled"


def test_unshipped_order_is_pending():
    assert status_for(None) == "pending"
