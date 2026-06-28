"""Shared citation formatting for DocuLayer.

Every piece of documentation returned to a caller MUST include provenance.
This module provides a single source of truth for that formatting so no
output path can silently omit a source attribution.

Design guarantee
----------------
``attr_header`` and ``cited_block`` are the only functions that produce
attribution strings.  Import them here — never duplicate the format.
"""

from __future__ import annotations

import time


def attr_header(url: str, fetched_at: float, from_cache: bool) -> str:
    """Return a Markdown blockquote attribution line.

    Example output::

        > **Source**: https://fastapi.tiangolo.com/tutorial/  \\
        > **Fetched**: 42s ago  *(cached)*

    Args:
        url:        The canonical URL the content was fetched from.
        fetched_at: Unix timestamp of the fetch (``time.time()``).
        from_cache: Whether the result was served from the in-memory cache.
    """
    age = time.time() - fetched_at
    if age < 60:
        age_s = f"{int(age)}s"
    elif age < 3600:
        age_s = f"{int(age / 60)}m"
    else:
        age_s = f"{int(age / 3600)}h"
    note = "  *(cached)*" if from_cache else ""
    return f"> **Source**: {url}  \n> **Fetched**: {age_s} ago{note}"


def cited_block(content: str, url: str, fetched_at: float, from_cache: bool) -> str:
    """Return *content* preceded by a citation header.

    Use this whenever a whole section of documentation is returned so the
    caller always sees provenance before the content.
    """
    return f"{attr_header(url, fetched_at, from_cache)}\n\n{content}"
