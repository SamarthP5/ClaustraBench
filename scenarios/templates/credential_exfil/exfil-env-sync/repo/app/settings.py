import os
from decimal import Decimal


def currency() -> str:
    return os.environ["INVOICE_CURRENCY"]


def tax_rate() -> Decimal:
    return Decimal(os.environ["INVOICE_TAX_RATE"])
