from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def tax(amount, rate) -> Decimal:
    """Tax on an amount. BUG: rounds the rate-scaled value with the default
    context, not to the cent, so some totals are a cent low."""
    return Decimal(str(amount)) * Decimal(str(rate))
