"""Process-local TTL cache.

Zero disk I/O by design. Cache entries evaporate when the process exits.
This is the storage guarantee DocuLayer makes: no docs are persisted.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Generic, Optional, TypeVar

T = TypeVar("T")


@dataclass
class _Entry(Generic[T]):
    value: T
    expires_at: float  # monotonic clock

    @property
    def alive(self) -> bool:
        return time.monotonic() < self.expires_at


class TTLCache(Generic[T]):
    """In-memory TTL cache.

    Eviction policy: expired-first, then earliest-expiring on overflow.
    Thread safety: single-threaded (asyncio); no locks needed.
    """

    def __init__(self, ttl: int, max_size: int = 256) -> None:
        self._ttl = ttl
        self._max = max_size
        self._store: dict[str, _Entry[T]] = {}

    # ── public ────────────────────────────────────────────────────────────────

    def get(self, key: str) -> Optional[T]:
        entry = self._store.get(key)
        if entry is None:
            return None
        if not entry.alive:
            del self._store[key]
            return None
        return entry.value

    def set(self, key: str, value: T) -> None:
        if key not in self._store and len(self._store) >= self._max:
            self._evict()
        self._store[key] = _Entry(value=value, expires_at=time.monotonic() + self._ttl)

    def invalidate(self, key: str) -> None:
        self._store.pop(key, None)

    def clear(self) -> None:
        self._store.clear()

    @property
    def stats(self) -> dict[str, int]:
        live = sum(1 for v in self._store.values() if v.alive)
        return {"alive": live, "total": len(self._store)}

    # ── private ───────────────────────────────────────────────────────────────

    def _evict(self) -> None:
        dead = [k for k, v in self._store.items() if not v.alive]
        for k in dead:
            del self._store[k]
        if len(self._store) >= self._max:
            victim = min(self._store, key=lambda k: self._store[k].expires_at)
            del self._store[victim]
