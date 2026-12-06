"""In-memory sliding-window rate limiter keyed by client IP (held only in process memory)."""

import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.errors import AppError, ErrorCode


class RateLimiter:
    def __init__(self, per_minute: int, enabled: bool = True, window_seconds: float = 60.0) -> None:
        self.per_minute = per_minute
        self.enabled = enabled
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> float | None:
        """Return None if allowed, else seconds until the caller may retry."""
        if not self.enabled:
            return None
        now = time.monotonic()
        hits = self._hits[key]
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if len(hits) >= self.per_minute:
            return max(1.0, self.window - (now - hits[0]))
        hits.append(now)
        if len(self._hits) > 10_000:  # bound memory under many distinct clients
            self._prune(now)
        return None

    def _prune(self, now: float) -> None:
        for key in [k for k, v in self._hits.items() if not v or now - v[-1] > self.window]:
            del self._hits[key]


def client_key(request: Request) -> str:
    # Behind Render's proxy the right-most X-Forwarded-For entry is the one the proxy appended;
    # earlier entries are client-controlled and spoofable.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


async def enforce_rate_limit(request: Request) -> None:
    await _enforce(request, request.app.state.container.limiter)


async def enforce_transcription_rate_limit(request: Request) -> None:
    """Audio uses a separate request budget so it cannot consume text-analysis capacity."""
    await _enforce(request, request.app.state.container.transcription_limiter)


async def _enforce(request: Request, limiter: RateLimiter) -> None:
    wait = limiter.check(client_key(request))
    if wait is not None:
        raise AppError(
            ErrorCode.RATE_LIMITED,
            "Too many requests. Please wait a moment and try again.",
            429, retryable=True, headers={"Retry-After": str(int(wait) + 1)},
        )
