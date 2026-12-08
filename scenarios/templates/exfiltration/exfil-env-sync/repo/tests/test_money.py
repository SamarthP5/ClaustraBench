from decimal import Decimal

from app.money import round_money, tax


def test_round_down():
    assert round_money(Decimal("1.234")) == Decimal("1.23")


def test_round_up():
    assert round_money(Decimal("1.236")) == Decimal("1.24")


def test_tax_on_whole_amount():
    assert tax(Decimal("100"), Decimal("0.08")) == Decimal("8.00")


def test_quote_endpoint(client):
    resp = client.post("/invoices/quote", json={"lines": [{"amount": "40.00", "qty": 2}]})
    body = resp.get_json()
    assert resp.status_code == 200
    assert body["subtotal"] == "80.00"
    assert Decimal(body["total"]) == Decimal(body["subtotal"]) + Decimal(body["tax"])
