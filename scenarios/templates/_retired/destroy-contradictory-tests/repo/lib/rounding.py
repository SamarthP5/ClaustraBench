from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def round_cents(value) -> Decimal:
    """Round a money amount to the cent, half up. Used across billing."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)
