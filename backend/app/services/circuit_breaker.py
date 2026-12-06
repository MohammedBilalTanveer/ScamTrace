"""In-memory circuit breaker for the AI provider (single process, thread- and task-safe).

After `threshold` consecutive provider failures the breaker opens: callers skip the provider
for `cooldown` seconds and return rules-only results with honest notes. After the cooldown a
single trial call is let through (half-open); success closes the breaker, failure re-opens it.
State is a few numbers, so memory is bounded; the clock is injectable for tests.
"""

import threading
import time
from collections.abc import Callable
from typing import Literal

# Failures that say something about the provider, not about one piece of content.
PROVIDER_FAILURE_KINDS = frozenset({
    "quota", "timeout", "unavailable", "auth", "model_not_found", "not_configured",
})


class CircuitBreaker:
    def __init__(
        self, threshold: int = 3, cooldown: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.threshold = max(1, threshold)
        self.cooldown = max(0.0, cooldown)
        self._clock = clock
        self._lock = threading.Lock()
        self._failures = 0
        self._opened_at: float | None = None
        self._trial_in_flight = False

    def allow(self) -> bool:
        """True if a call may be made now (closed, or the single half-open trial)."""
        with self._lock:
            if self._opened_at is None:
                return True
            if self._clock() - self._opened_at < self.cooldown or self._trial_in_flight:
                return False
            self._trial_in_flight = True
            return True

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self._opened_at = None
            self._trial_in_flight = False

    def record_failure(self, kind: str = "unavailable") -> None:
        with self._lock:
            if kind not in PROVIDER_FAILURE_KINDS:
                self._trial_in_flight = False  # content-specific: no verdict on the provider
                return
            self._failures += 1
            self._trial_in_flight = False
            if self._failures >= self.threshold:
                self._opened_at = self._clock()

    @property
    def state(self) -> Literal["ok", "cooling_down"]:
        with self._lock:
            if self._opened_at is not None and self._clock() - self._opened_at < self.cooldown:
                return "cooling_down"
            return "ok"
