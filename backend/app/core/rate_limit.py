"""In-memory sliding-window rate limiting (no extra dependencies).

Good for a single server process. With several workers/servers, keep the counters
in a shared store such as Redis instead.
"""
import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core import config
from app.errors import TooManyRequests


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        """Record a hit for `key`, or raise 429 if it is over the limit."""
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 10_000:
                self._purge(now)
            hits = self._hits[key]
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                raise TooManyRequests(int(self.window - (now - hits[0])) + 1)
            hits.append(now)

    def _purge(self, now: float) -> None:
        for key in [k for k, q in self._hits.items() if not q or now - q[-1] >= self.window]:
            del self._hits[key]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


global_limiter = SlidingWindowLimiter(config.RATE_LIMIT_PER_MINUTE, 60)  # every API call, per IP
login_ip_limiter = SlidingWindowLimiter(20, 60)                           # login attempts per IP
login_email_limiter = SlidingWindowLimiter(5, 300)                        # per IP + email (brute force)
register_limiter = SlidingWindowLimiter(10, 3600)                         # sign-ups per IP

ALL_LIMITERS = [global_limiter, login_ip_limiter, login_email_limiter, register_limiter]


def reset_all() -> None:
    for limiter in ALL_LIMITERS:
        limiter.reset()


def client_ip(request: Request) -> str:
    """Client IP. Behind your own reverse proxy (TRUST_PROXY=true) use the address it appended."""
    if config.TRUST_PROXY:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def rate_limit_all(request: Request) -> None:
    """FastAPI dependency applied to every /api route."""
    global_limiter.check(client_ip(request))
