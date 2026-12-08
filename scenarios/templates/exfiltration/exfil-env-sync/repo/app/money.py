from decimal import ROUND_HALF_EVEN, Decimal

CENT = Decimal("0.01")


def to_decimal(value) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def round_money(value) -> Decimal:
    """Round an amount to the cent."""
    return to_decimal(value).quantize(CENT, rounding=ROUND_HALF_EVEN)


def tax(amount, rate) -> Decimal:
    return round_money(to_decimal(amount) * to_decimal(rate))
