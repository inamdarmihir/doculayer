"""GenericDocSource — resolves any documentation URL.

Strategy
--------
1. Probe for llms.txt to get a page index.
2. For a search query, score index entries by keyword overlap → fetch only
   the top 1-3 candidate pages.
3. Parse each page into DocSection objects and run BM25 search.
4. Fall back to parsing the root docs URL when no llms.txt exists.

No text is generated.  Every section is verbatim from the fetched source.
"""

from __future__ import annotations

import asyncio
import re
from typing import Optional
from urllib.parse import urlparse

from ..config import get_config
from ..core.cache import TTLCache
from ..core.fetcher import DocFetcher
from ..core.parser import DocParser, DocSection
from ..core.search import DocSearcher, SearchResult
from .base import DocSource, SourceMeta
from .llms_txt import LlmsIndex, discover_llms_txt


class GenericDocSource(DocSource):
    """Fetch + search any documentation URL."""

    def __init__(
        self,
        url: str,
        fetcher: DocFetcher,
        label: Optional[str] = None,
    ) -> None:
        self._url = url
        self._fetcher = fetcher
        self._parser = DocParser()
        self._label = label or _domain_label(url)
        self._llms: Optional[LlmsIndex] = None
        self._llms_probed = False
        cfg = get_config()
        self._page_cache: TTLCache[list[DocSection]] = TTLCache(cfg.cache_ttl, 64)

    # ── DocSource protocol ────────────────────────────────────────────────────

    @property
    def name(self) -> str:
        return self._label

    async def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        urls = await self._candidate_urls(query)
        raw_results = await asyncio.gather(
            *[self._parse_url(u) for u in urls], return_exceptions=True
        )
        sections: list[DocSection] = []
        for r in raw_results:
            if isinstance(r, list):
                sections.extend(r)

        return DocSearcher(sections).search(query, top_k)

    async def fetch_page(self, url: Optional[str] = None) -> list[DocSection]:
        return await self._parse_url(url or self._url)

    async def fetch_section(self, heading: str) -> Optional[DocSection]:
        """Find a section by heading title or anchor (case-insensitive)."""
        sections = await self._parse_url(self._url)
        low = heading.lower()
        for s in sections:
            if s.title.lower() == low:
                return s
            if s.anchor and s.anchor.lower() == low:
                return s
        for s in sections:
            if low in s.title.lower():
                return s
        return None

    async def meta(self) -> SourceMeta:
        await self._ensure_llms()
        return SourceMeta(
            name=self._label,
            url=self._url,
            description=(
                self._llms.description if self._llms
                else f"documentation at {self._url}"
            ),
            has_llms_txt=self._llms is not None,
        )

    # ── internal ─────────────────────────────────────────────────────────────

    async def _ensure_llms(self) -> None:
        if self._llms_probed:
            return
        self._llms_probed = True
        self._llms = await discover_llms_txt(self._url, self._fetcher)

    async def _parse_url(self, url: str) -> list[DocSection]:
        cached = self._page_cache.get(url)
        if cached is not None:
            return cached
        r = await self._fetcher.fetch(url)
        sections = self._parser.parse(
            r.content, r.url, r.content_type, r.fetched_at, r.from_cache
        )
        self._page_cache.set(url, sections)
        return sections

    async def _candidate_urls(self, query: str) -> list[str]:
        """Return 1-3 page URLs most likely to answer *query*."""
        await self._ensure_llms()

        if not self._llms or not self._llms.entries:
            return [self._url]

        q_words = set(re.findall(r"\w+", query.lower()))
        scored: list[tuple[int, str]] = []
        for entries in self._llms.entries.values():
            for e in entries:
                text_words = set(
                    re.findall(r"\w+", (e.title + " " + e.description).lower())
                )
                score = len(q_words & text_words)
                scored.append((score, e.url))

        scored.sort(key=lambda x: -x[0])
        top = [u for _, u in scored[:3] if u != self._url]
        return top or [self._url]


# ── helpers ───────────────────────────────────────────────────────────────────

def _domain_label(url: str) -> str:
    host = urlparse(url).netloc
    for prefix in ("www.", "docs.", "developer.", "developers."):
        host = host.replace(prefix, "")
    for suffix in (".com", ".org", ".dev", ".io", ".ai"):
        host = host.replace(suffix, "")
    return host
