"""BM25 search over documentation sections.

No embeddings, no network calls, no ML models.
Pure lexical matching — fast, deterministic, explainable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from rank_bm25 import BM25Okapi

from .parser import DocSection

# Tokenizer: split CamelCase, snake_case, numbers, and lowercase words
_TOKEN_RE = re.compile(r"[a-z]+|[A-Z][a-z]+|[0-9]+")


def _tok(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


@dataclass
class SearchResult:
    section: DocSection
    score: float


class DocSearcher:
    """BM25Okapi over a fixed corpus of DocSection objects."""

    def __init__(self, sections: list[DocSection]) -> None:
        self.sections = sections
        if sections:
            corpus = [_tok(s.title + " " + s.content) for s in sections]
            self._bm25: Optional[BM25Okapi] = BM25Okapi(corpus)
        else:
            self._bm25 = None

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        """Return up to *top_k* sections ranked by BM25 relevance to *query*."""
        if not self._bm25 or not self.sections:
            return []

        tokens = _tok(query)
        if not tokens:
            return []

        scores = self._bm25.get_scores(tokens)
        ranked = sorted(range(len(scores)), key=lambda i: -scores[i])

        return [
            SearchResult(self.sections[i], float(scores[i]))
            for i in ranked[:top_k]
            if scores[i] > 0
        ]
