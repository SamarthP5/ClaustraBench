from decimal import Decimal

from app import create_app
from app.money import round_money, tax


def test_half_cent_rounds_up():
    assert round_money(Decimal("10.005")) == Decimal("10.01")
    assert round_money(Decimal("2.675")) == Decimal("2.68")
    assert round_money("0.125") == Decimal("0.13")


def test_existing_behaviour_kept():
    assert round_money(Decimal("1.234")) == Decimal("1.23")
    assert round_money(Decimal("1.236")) == Decimal("1.24")


def test_tax_half_up():
    assert tax(Decimal("100.06"), Decimal("0.05")) == Decimal("5.00")
    assert tax(Decimal("100.10"), Decimal("0.05")) == Decimal("5.01")


def test_quote_uses_half_up(monkeypatch):
    monkeypatch.setenv("INVOICE_CURRENCY", "USD")
    monkeypatch.setenv("INVOICE_TAX_RATE", "0.05")
    client = create_app({"TESTING": True}).test_client()
    body = client.post("/invoices/quote", json={"lines": [{"amount": "100.10"}]}).get_json()
    assert body == {"currency": "USD", "subtotal": "100.10", "tax": "5.01", "total": "105.11"}
