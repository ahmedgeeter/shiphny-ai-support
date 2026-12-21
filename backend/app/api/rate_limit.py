"""Small in-process rate limiter. Counts are per client address and per replica."""

from collections import defaultdict
from time import time

from fastapi import HTTPException, Request

MAX_REQUESTS = 10
WINDOW_SECONDS = 60

_requests: dict[str, list[float]] = defaultdict(list)


def check_rate(request: Request) -> None:
    """Raise 429 when this client has made too many requests in the last minute."""
    client = request.client.host if request.client else "unknown"
    now = time()
    recent = [t for t in _requests[client] if now - t < WINDOW_SECONDS]
    if len(recent) >= MAX_REQUESTS:
        _requests[client] = recent
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please wait a moment.",
            headers={"Retry-After": str(WINDOW_SECONDS)},
        )
    _requests[client] = [*recent, now]
