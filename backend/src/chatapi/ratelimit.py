"""A per-key token-bucket rate limiter.

Each API key gets a bucket of ``per_minute`` tokens that refills continuously; a request takes one and
is refused when the bucket is empty. The clock is injectable so the behaviour is tested deterministically
rather than with sleeps.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class _Bucket:
    tokens: float
    updated: float


@dataclass
class RateLimiter:
    per_minute: int
    now: Callable[[], float] = time.monotonic
    _buckets: dict[str, _Bucket] = field(default_factory=dict)

    def allow(self, key: str) -> bool:
        capacity = float(self.per_minute)
        refill_per_sec = self.per_minute / 60.0
        t = self.now()
        bucket = self._buckets.get(key)
        if bucket is None:
            self._buckets[key] = _Bucket(tokens=capacity - 1.0, updated=t)
            return True
        bucket.tokens = min(capacity, bucket.tokens + (t - bucket.updated) * refill_per_sec)
        bucket.updated = t
        if bucket.tokens >= 1.0:
            bucket.tokens -= 1.0
            return True
        return False
