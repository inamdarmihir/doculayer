"""DocuLayer: live documentation access layer for AI agents.

Zero hallucination — content is fetched verbatim from source, never generated.
No disk storage  — ephemeral in-memory TTL cache only.
Quick access     — llms.txt-first with BM25 section search.

Quick start
-----------
    import asyncio
    from doculayer import search, fetch

    results = asyncio.run(search("dependency injection", "fastapi"))
    for r in results:
        print(r.section.source_url, r.score)
        print(r.section.trimmed(200))

    content = asyncio.run(fetch("httpx", section="AsyncClient"))
    print(content)
"""

from __future__ import annotations

from .config import DocuLayerConfig, get_config
from .core.fetcher import DocFetcher, FetchResult
from .core.parser import DocParser, DocSection
from .core.search import DocSearcher, SearchResult
from .sources.generic import GenericDocSource
from .sources.registry import resolve_identifier

__version__ = "0.1.0"
__all__ = [
    "DocuLayerConfig",
    "get_config",
    "DocFetcher",
    "FetchResult",
    "DocParser",
    "DocSection",
    "DocSearcher",
    "SearchResult",
    "GenericDocSource",
    "resolve_identifier",
    "search",
    "fetch",
]

# ── module-level singleton fetcher ────────────────────────────────────────────

_fetcher: DocFetcher | None = None


def _get_fetcher() -> DocFetcher:
    global _fetcher
    if _fetcher is None:
        cfg = get_config()
        _fetcher = DocFetcher(
            ttl=cfg.cache_ttl,
            max_size=cfg.max_cache_size,
            timeout=cfg.fetch_timeout,
            max_bytes=cfg.max_fetch_bytes,
        )
    return _fetcher


# ── high-level async API ──────────────────────────────────────────────────────

async def search(
    query: str,
    identifier: str,
    top_k: int = 5,
) -> list[SearchResult]:
    """Search live documentation for *query*.

    Args:
        query:      What to find — e.g. ``"dependency injection"``.
        identifier: Package name or URL — ``"fastapi"``, ``"pypi:httpx"``,
                    ``"npm:react"``, ``"https://docs.example.com"``.
        top_k:      Maximum number of sections to return.

    Returns:
        List of :class:`SearchResult` objects.  Every section is verbatim
        text from the source — ``section.source_url`` identifies the origin.

    Raises:
        ValueError: if *identifier* cannot be resolved to a URL.
    """
    url = await resolve_identifier(identifier)
    if not url:
        raise ValueError(f"Cannot resolve documentation source: {identifier!r}")
    return await GenericDocSource(url, _get_fetcher(), label=identifier).search(
        query, top_k
    )


async def fetch(
    identifier: str,
    section: str | None = None,
) -> str:
    """Fetch documentation for *identifier*.

    Args:
        identifier: Package name or URL.
        section:    Optional heading to extract — e.g. ``"Installation"``.

    Returns:
        Markdown string with a source attribution header.
        Content is verbatim from the fetched page.

    Raises:
        ValueError: if *identifier* cannot be resolved.
    """
    url = await resolve_identifier(identifier)
    if not url:
        raise ValueError(f"Cannot resolve documentation source: {identifier!r}")

    src = GenericDocSource(url, _get_fetcher(), label=identifier)
    cfg = get_config()

    if section:
        s = await src.fetch_section(section)
        if s:
            return f"> **Source**: {s.source_url}\n\n{s.content}"
        return f"Section '{section}' not found in {identifier} docs."

    sections = await src.fetch_page()
    if not sections:
        return f"No content found at {url}"

    s0 = sections[0]
    header = f"> **Source**: {s0.source_url}  \n> **Fetched**: {s0.fetched_at:.0f}\n\n"
    limit = cfg.max_section_words * 4
    parts: list[str] = []
    total = 0
    for s in sections:
        wc = len(s.content.split())
        if total + wc > limit:
            parts.append("*(truncated — use `section=` for targeted access)*")
            break
        parts.append(s.content)
        total += wc

    return header + "\n\n".join(parts)
