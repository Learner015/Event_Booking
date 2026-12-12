from app.errors import BadRequest


def require_positive_int(value, message: str) -> int:
    """Accept only real integers >= 1 (rejects bool, floats, strings)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise BadRequest(message)
    return value
