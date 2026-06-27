"""Abstract base for documentation sources."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from ..core.parser import DocSection
from ..core.search import SearchResult


@dataclass
class SourceMeta:
    name: str
    url: str
    description: str = ""
    has_llms_txt: bool = False


class DocSource(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    async def search(self, query: str, top_k: int = 5) -> list[SearchResult]: ...

    @abstractmethod
    async def fetch_page(self, url: Optional[str] = None) -> list[DocSection]: ...

    @abstractmethod
    async def meta(self) -> SourceMeta: ...
