"""Sliding-window in-memory rate limiter for authentication endpoints."""

from collections import defaultdict, deque
from threading import Lock
import time

from fastapi import HTTPException, status


class LoginRateLimiter:
    """Thread-safe sliding-window rate limiter keyed by client IP + normalized email."""

    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, bucket: deque[float], cutoff: float) -> None:
        while bucket and bucket[0] < cutoff:
            bucket.popleft()

    def check_allowed(self, key: str, max_attempts: int, window_seconds: int) -> None:
        """Raise 429 Too Many Requests if attempts within the window exceed max_attempts."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._attempts[key]
            self._prune(bucket, cutoff)
            if len(bucket) >= max_attempts:
                retry_after = max(1, int(bucket[0] + window_seconds - now))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many failed login attempts. Please wait before trying again.",
                    headers={"Retry-After": str(retry_after)},
                )

    def record_failure(self, key: str, window_seconds: int) -> None:
        """Record a failed login attempt for the given key."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._attempts[key]
            self._prune(bucket, cutoff)
            bucket.append(now)

    def reset_key(self, key: str) -> None:
        """Clear failed attempts for a key after a successful login."""
        with self._lock:
            self._attempts.pop(key, None)

    def clear_all(self) -> None:
        """Reset all tracked buckets (intended for isolated tests)."""
        with self._lock:
            self._attempts.clear()


login_rate_limiter = LoginRateLimiter()
