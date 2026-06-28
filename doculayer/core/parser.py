"""Parse HTML or Markdown documentation into a flat list of DocSection objects.

Sections map 1-to-1 with headings.  The parser never generates text —
every word in a DocSection came verbatim from the fetched source.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Optional

import markdownify
from bs4 import BeautifulSoup

from .citation import attr_header


@dataclass
class DocSection:
    title: str
    content: str        # Markdown, verbatim from source
    level: int          # heading depth: 0 = pre-heading preamble, 1-6 = h1-h6
    anchor: Optional[str]
    source_url: str
    fetched_at: float   = field(default_factory=time.time)
    from_cache: bool    = False

    def trimmed(self, max_words: int) -> str:
        """Return content, hard-truncated to *max_words*."""
        words = self.content.split()
        if len(words) <= max_words:
            return self.content
        return " ".join(words[:max_words]) + "\n\n*(content truncated)*"

    @property
    def cited_content(self) -> str:
        """Content with a Markdown blockquote citation prepended.

        Use this property whenever returning documentation to a caller so
        provenance is structurally inseparable from the text.  Example::

            > **Source**: https://fastapi.tiangolo.com/tutorial/
            > **Fetched**: 12s ago

            ## Dependency Injection
            ...
        """
        return f"{attr_header(self.source_url, self.fetched_at, self.from_cache)}\n\n{self.content}"


# ── HTML noise selectors ──────────────────────────────────────────────────────

_NOISE_SEL = [
    "nav", "header", "footer", "aside",
    ".sidebar", ".nav", ".navbar", ".header", ".footer",
    ".toc", ".table-of-contents", "#sidebar", ".breadcrumb",
    ".pagination", ".cookie-banner", ".advertisement",
    "[role=navigation]", "[role=banner]", "[role=complementary]",
    "script", "style", "noscript", "iframe",
]

# Heading pattern: lines starting with 1-6 # characters
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)
# Pandoc-style heading anchors: {#my-anchor}
_ANCHOR_RE  = re.compile(r"\{#([^}]+)\}")


class DocParser:
    """Stateless parser for HTML and Markdown documentation pages."""

    def parse(
        self,
        content: str,
        url: str,
        content_type: str = "text/html",
        fetched_at: float = 0.0,
        from_cache: bool = False,
    ) -> list[DocSection]:
        """Parse *content* into sections.

        HTML is stripped and converted to Markdown first.
        Markdown is split at heading boundaries.
        """
        ts = fetched_at or time.time()
        if "html" in content_type.lower():
            md = self._html_to_md(content)
        else:
            md = content
        return self._split_md(md, url, ts, from_cache)

    # ── private ───────────────────────────────────────────────────────────────

    @staticmethod
    def _html_to_md(html: str) -> str:
        soup = BeautifulSoup(html, "lxml")

        # Strip navigation / chrome
        for sel in _NOISE_SEL:
            for el in soup.select(sel):
                el.decompose()

        # Find main content region
        main = (
            soup.find("main")
            or soup.find(id=re.compile(r"^(content|main|body)$", re.I))
            or soup.find(
                class_=re.compile(r"\b(content|main|body|article|post|docs)\b", re.I)
            )
            or soup.find("article")
            or soup.body
        )

        return markdownify.markdownify(
            str(main or soup), heading_style="ATX", strip=["img"]
        )

    @staticmethod
    def _split_md(
        md: str, url: str, fetched_at: float, from_cache: bool
    ) -> list[DocSection]:
        md = re.sub(r"\n{3,}", "\n\n", md.strip())
        matches = list(_HEADING_RE.finditer(md))
        sections: list[DocSection] = []

        if not matches:
            if md.strip():
                sections.append(
                    DocSection("Documentation", md.strip(), 0, None, url, fetched_at, from_cache)
                )
            return sections

        # Content that appears before the first heading
        preamble = md[: matches[0].start()].strip()
        if preamble:
            sections.append(DocSection("Overview", preamble, 0, None, url, fetched_at, from_cache))

        for i, m in enumerate(matches):
            level = len(m.group(1))
            raw_title = m.group(2).strip()

            anchor_m = _ANCHOR_RE.search(raw_title)
            anchor   = anchor_m.group(1) if anchor_m else None
            title    = _ANCHOR_RE.sub("", raw_title).strip()

            body_start = m.end()
            body_end   = matches[i + 1].start() if i + 1 < len(matches) else len(md)
            body       = md[body_start:body_end].strip()

            full = f"{'#' * level} {title}\n\n{body}" if body else f"{'#' * level} {title}"
            sections.append(
                DocSection(title, full, level, anchor, url, fetched_at, from_cache)
            )

        return sections
