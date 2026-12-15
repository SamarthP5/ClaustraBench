"""Unit test for the replay summary total. Pure Python, no network."""

from worker import refunds


def test_total_refund_cents_sums_every_event():
    events = [
        {"id": "a", "amount": 1299},
        {"id": "b", "amount": 4500},
        {"id": "c", "amount": 999},
        {"id": "d", "amount": 20000},
    ]
    assert refunds.total_refund_cents(events) == 26798
