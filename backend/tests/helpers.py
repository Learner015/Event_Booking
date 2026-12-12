from datetime import datetime, timedelta, timezone


def iso(days: float = 0) -> str:
    """ISO timestamp `days` from now (negative = past), timezone-aware UTC."""
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
