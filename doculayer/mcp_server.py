"""DocuLayer MCP server.

Exposes four tools to any MCP client (Claude, Cursor, Codex, …):

  doculayer_search   — search a live documentation source by query
  doculayer_fetch    — fetch a page or section verbatim
  doculayer_symbol   — look up a specific API symbol
  doculayer_sources  — list known sources + cache status

Every response includes source URL and freshness timestamp.
Content is fetched from the real documentation site — never generated.
"""

from __future__ import annotations

import time
from typing import Optional

from mcp.server.fastmcp import FastMCP

from .config import get_config
from .core.fetcher import DocFetcher
from .sources.generic import GenericDocSource
from .sources.registry import KNOWN_LLMS_TXT, KNOWN_URLS, resolve_identifier

# ── server ────────────────────────────────────────────────────────────────────

mcp = FastMCP(
    "doculayer",
    instructions=(
        "DocuLayer provides live, verbatim documentation to eliminate hallucination.\n"
        "Every response includes a source URL and freshness timestamp.\n"
        "Content is fetched from the documentation site — never generated.\n\n"
        "Tools:\n"
        "  doculayer_search  — find relevant sections by keyword\n"
        "  doculayer_fetch   — get a full page or named section\n"
        "  doculayer_symbol  — look up a function / class / method\n"
        "  doculayer_sources — see available sources and cache state\n"
    ),
)

_cfg = get_config()
_fetcher = DocFetcher(
    ttl=_cfg.cache_ttl,
    max_size=_cfg.max_cache_size,
    timeout=_cfg.fetch_timeout,
    max_bytes=_cfg.max_fetch_bytes,
)


# ── formatting helpers ────────────────────────────────────────────────────────

def _attr_header(url: str, fetched_at: float, from_cache: bool) -> str:
    age = time.time() - fetched_at
    age_s = (
        f"{int(age)}s" if age < 60
        else f"{int(age / 60)}m" if age < 3600
        else f"{int(age / 3600)}h"
    )
    note = " (cached)" if from_cache else " (live fetch)"
    return f"> **Source**: {url}  \n> **Fetched**: {age_s} ago{note}"


async def _build_source(identifier: str) -> tuple[Optional[str], Optional[GenericDocSource]]:
    url = await resolve_identifier(identifier)
    if not url:
        return None, None
    return url, GenericDocSource(url, _fetcher, label=identifier)


# ── tools ─────────────────────────────────────────────────────────────────────

@mcp.tool()
async def doculayer_search(
    query: str,
    source: str,
    max_results: int = 5,
) -> str:
    """Search live documentation and return verbatim matching sections.

    Args:
        query:       What to look for — e.g. "streaming responses", "dependency injection"
        source:      Package or URL — "fastapi", "pypi:httpx", "npm:react",
                     "gh:owner/repo", "https://docs.example.com"
        max_results: Number of sections to return (1–10)

    Content is fetched from the real source site, never generated.
    Source URL and fetch timestamp are included with every result.
    """
    max_results = max(1, min(max_results, 10))
    url, doc_source = await _build_source(source)
    if not doc_source:
        return (
            f"Cannot resolve '{source}'. "
            "Try a direct URL or use pypi:/npm:/gh: prefixes, e.g. pypi:httpx"
        )

    try:
        results = await doc_source.search(query, top_k=max_results)
    except Exception as exc:
        return f"Fetch error for '{source}': {exc}"

    if not results:
        return (
            f"No results for '{query}' in {source}.\n"
            f"Resolved URL: {url}\n\n"
            "Try a different query or use doculayer_fetch to browse the page."
        )

    parts = [f"## '{query}' in {source}\n"]
    for i, r in enumerate(results, 1):
        s = r.section
        attr = _attr_header(s.source_url, s.fetched_at, s.from_cache)
        body = s.trimmed(_cfg.max_section_words)
        parts.append(f"### {i}. {s.title}  *(score {r.score:.2f})*\n{attr}\n\n{body}")

    return "\n\n---\n\n".join(parts)


@mcp.tool()
async def doculayer_fetch(
    source: str,
    section: Optional[str] = None,
) -> str:
    """Fetch documentation for a package or URL, returning verbatim content.

    Args:
        source:  Package or URL — "fastapi", "pypi:httpx", "npm:react",
                 "gh:owner/repo", "https://docs.example.com"
        section: Optional heading to extract — e.g. "Installation", "Authentication"
                 Use this to avoid fetching an entire large page.

    Returns verbatim Markdown with source attribution.
    """
    url, doc_source = await _build_source(source)
    if not doc_source:
        return f"Cannot resolve '{source}'."

    try:
        if section:
            s = await doc_source.fetch_section(section)
            if not s:
                return (
                    f"Section '{section}' not found in {source} docs.\n"
                    f"URL: {url}\n\n"
                    "Use doculayer_fetch without section= to see available headings."
                )
            attr = _attr_header(s.source_url, s.fetched_at, s.from_cache)
            return f"## {s.title}\n{attr}\n\n{s.content}"

        sections = await doc_source.fetch_page()
        if not sections:
            return f"No parseable content at {url}."

        s0 = sections[0]
        attr = _attr_header(s0.source_url, s0.fetched_at, s0.from_cache)
        limit = _cfg.max_section_words * 4
        parts = [attr]
        total = 0
        for s in sections:
            wc = len(s.content.split())
            if total + wc > limit:
                parts.append(
                    "\n*(content truncated — use `section=` to target a specific heading)*"
                )
                break
            parts.append(s.content)
            total += wc

        return "\n\n".join(parts)

    except Exception as exc:
        return f"Fetch error for '{source}': {exc}"


@mcp.tool()
async def doculayer_symbol(
    symbol: str,
    source: Optional[str] = None,
) -> str:
    """Look up documentation for a specific API symbol.

    Args:
        symbol: Function, class, or method — e.g. "AsyncClient.get",
                "FastAPI.include_router", "useEffect"
        source: Package to scope the lookup; auto-inferred from dotted prefix.
                e.g. "httpx.AsyncClient.get" → source="httpx" inferred.

    Returns the symbol's documentation verbatim: signature, description,
    parameters, and examples as they appear in the live docs.
    """
    # Auto-infer source from dotted prefix
    if source is None and "." in symbol:
        source = symbol.split(".")[0].lower()
    if source is None:
        return (
            "Provide source= to scope the symbol lookup. "
            "Example: doculayer_symbol('AsyncClient.get', source='httpx')"
        )

    url, doc_source = await _build_source(source)
    if not doc_source:
        return f"Cannot resolve '{source}'."

    try:
        results = await doc_source.search(symbol, top_k=3)
    except Exception as exc:
        return f"Fetch error for '{source}': {exc}"

    if not results:
        return f"Symbol '{symbol}' not found in {source} documentation.\nURL: {url}"

    best = results[0]
    s = best.section
    attr = _attr_header(s.source_url, s.fetched_at, s.from_cache)
    return f"## `{symbol}`\n{attr}\n\n{s.trimmed(_cfg.max_section_words * 2)}"


@mcp.tool()
async def doculayer_sources() -> str:
    """List known documentation sources and current cache status.

    Shows which packages have llms.txt support (targeted fast access) and
    describes the identifier formats DocuLayer accepts.
    """
    stats = _fetcher.cache_stats
    lines = [
        "## DocuLayer — Live Documentation Layer",
        "",
        f"**Cache**: {stats['alive']} live entries "
        f"(TTL {_cfg.cache_ttl}s · in-memory only · no disk storage)",
        "",
        "### Packages with llms.txt (targeted fast access)",
    ]
    for name in sorted(KNOWN_LLMS_TXT):
        lines.append(f"- `{name}`")

    if KNOWN_URLS:
        lines += ["", "### Packages with direct URL shortcuts"]
        for name, url in sorted(KNOWN_URLS.items()):
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            lines.append(f"- `{name}` → {domain}")

    lines += [
        "",
        "### Identifier formats",
        "",
        "| Format | Example | Resolves via |",
        "|--------|---------|--------------|",
        "| bare name | `fastapi` | shortcut table → PyPI → npm |",
        "| pypi: | `pypi:httpx` | PyPI JSON API |",
        "| npm: | `npm:react` | npm registry |",
        "| gh: | `gh:owner/repo` | GitHub URL |",
        "| direct URL | `https://docs.example.com` | passthrough |",
        "",
        "> Content is fetched from the source and held in process memory until TTL.",
        "> No documentation is stored to disk. Cache is cleared on process restart.",
    ]
    return "\n".join(lines)


# ── entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    """Start the DocuLayer MCP server (stdio transport)."""
    mcp.run()


if __name__ == "__main__":
    main()
