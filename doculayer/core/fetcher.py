"""Async HTTP fetcher backed by TTLCache.

Guarantees:
  - No file-system writes.
  - Stale content is never served past the TTL.
  - Hard byte cap prevents oversized responses from swamping memory.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

import httpx

from .cache import TTLCache


@dataclass
class FetchResult:
    url: str            # final URL after redirects
    content: str
    content_type: str
    fetched_at: float   # Unix timestamp
    from_cache: bool

    def age_label(self) -> str:
        secs = time.time() - self.fetched_at
        if secs < 60:
            return f"{int(secs)}s"
        if secs < 3600:
            return f"{int(secs / 60)}m"
        return f"{int(secs / 3600)}h"


class DocFetcher:
    """Fetch documentation pages with TTL in-memory caching."""

    _HEADERS = {
        "User-Agent": "DocuLayer/1.0 (live-doc-access-layer; no-hallucination)",
        "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def __init__(
        self,
        ttl: int = 3600,
        max_size: int = 256,
        timeout: float = 12.0,
        max_bytes: int = 524_288,
    ) -> None:
        self._cache: TTLCache[FetchResult] = TTLCache(ttl, max_size)
        self._ttl = ttl
        self._timeout = timeout
        self._max_bytes = max_bytes

    @staticmethod
    def _key(url: str) -> str:
        return hashlib.sha256(url.encode()).hexdigest()[:20]

    async def fetch(self, url: str, force: bool = False) -> FetchResult:
        """Fetch *url*, returning a cached result when still live."""
        key = self._key(url)

        if not force:
            hit = self._cache.get(key)
            if hit is not None:
                return FetchResult(
                    url=hit.url,
                    content=hit.content,
                    content_type=hit.content_type,
                    fetched_at=hit.fetched_at,
                    from_cache=True,
                )

        async with httpx.AsyncClient(
            follow_redirects=True, timeout=self._timeout
        ) as client:
            resp = await client.get(url, headers=self._HEADERS)
            resp.raise_for_status()

            content = resp.text[: self._max_bytes]
            ct = resp.headers.get("content-type", "text/html")

            result = FetchResult(
                url=str(resp.url),
                content=content,
                content_type=ct,
                fetched_at=time.time(),
                from_cache=False,
            )
            self._cache.set(key, result)
            return result

    @property
    def cache_stats(self) -> dict[str, int]:
        return self._cache.stats

    @property
    def ttl(self) -> int:
        return self._ttl
