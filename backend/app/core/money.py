"""Money helpers. Amounts are stored as integer cents so arithmetic is always exact."""
from decimal import ROUND_HALF_UP, Decimal


def to_cents(amount: float | str) -> int:
    """19.99 -> 1999. Goes through str() so binary-float noise can't leak in."""
    return int((Decimal(str(amount)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def from_cents(cents: int) -> float:
    return cents / 100


def has_at_most_two_decimals(amount: float) -> bool:
    return Decimal(str(amount)).as_tuple().exponent >= -2
