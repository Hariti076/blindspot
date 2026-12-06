from __future__ import annotations

import time

from fastapi import HTTPException


class RateLimiter:
    """5 attempts per minute, then an increasing backoff."""

    def __init__(self) -> None:
        self.hits: dict[str, list[float]] = {}
        self.blocked_until: dict[str, float] = {}
        self.overflow: dict[str, int] = {}

    def reset(self) -> None:
        self.hits.clear()
        self.blocked_until.clear()
        self.overflow.clear()

    def hit(self, key: str, limit: int = 5, window: float = 60) -> None:
        now = time.time()
        until = self.blocked_until.get(key, 0)
        if now < until:
            wait = int(until - now) + 1
            raise HTTPException(status_code=429, detail="Too many attempts. Try again shortly.", headers={"Retry-After": str(wait)})
        recent = [stamp for stamp in self.hits.get(key, []) if now - stamp < window]
        if len(recent) >= limit:
            self.overflow[key] = self.overflow.get(key, 0) + 1
            delay = min(300, 30 * self.overflow[key])
            self.blocked_until[key] = now + delay
            self.hits[key] = recent
            raise HTTPException(
                status_code=429,
                detail="Too many attempts. Try again shortly.",
                headers={"Retry-After": str(delay)},
            )
        recent.append(now)
        self.hits[key] = recent


limiter = RateLimiter()
