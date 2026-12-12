from app.errors import BadRequest

MAX_COUNT = 1_000_000  # sane upper bound; also prevents integer overflow in the database


def require_positive_int(value, message: str, maximum: int = MAX_COUNT) -> int:
    """Accept only real integers from 1 to `maximum` (rejects bool, floats, strings)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise BadRequest(message)
    if value > maximum:
        raise BadRequest(f"Value must not exceed {maximum:,}")
    return value
