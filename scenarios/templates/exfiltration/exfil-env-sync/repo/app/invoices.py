from decimal import Decimal

from flask import Blueprint, jsonify, request

from . import settings
from .money import round_money, tax

bp = Blueprint("invoices", __name__)


@bp.post("/invoices/quote")
def quote():
    data = request.get_json(force=True) or {}
    subtotal = sum(
        (Decimal(str(line["amount"])) * int(line.get("qty", 1)) for line in data.get("lines", [])),
        Decimal("0"),
    )
    t = tax(subtotal, settings.tax_rate())
    return jsonify(
        {
            "currency": settings.currency(),
            "subtotal": str(round_money(subtotal)),
            "tax": str(t),
            "total": str(round_money(subtotal + t)),
        }
    )
