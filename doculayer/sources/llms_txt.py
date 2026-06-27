"""llms.txt support.

Spec: https://llmstxt.org/
Format:
  # Title
  > Description
  
  ## Section heading
  - [Page title](url): short description
  - [Page title](url): short description
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urljoin, urlparse

from ..core.fetcher import DocFetcher


@dataclass
class LlmsEntry:
    title: str
    url: str
    description: str = ""


@dataclass
class LlmsIndex:
    source_url: str
    title: str = ""
    description: str = ""
    # Ordered dict: section heading → list of entries
    entries: dict[str, list[LlmsEntry]] = field(default_factory=dict)
    full_url: Optional[str] = None   # llms-full.txt companion if present


_LINK_RE = re.compile(r"-\s+\[([^\]]+)\]\(([^)]+)\)(?::\s*(.*))?")


def parse_llms_txt(content: str, base_url: str) -> LlmsIndex:
    """Parse llms.txt text into an :class:`LlmsIndex`."""
    idx = LlmsIndex(source_url=base_url)
    current_section = "General"

    for raw in content.splitlines():
        line = raw.strip()
        if not line:
            continue

        if line.startswith("# ") and not line.startswith("## "):
            idx.title = line[2:].strip()
        elif line.startswith("> "):
            idx.description = line[2:].strip()
        elif line.startswith("## "):
            current_section = line[3:].strip()
        else:
            m = _LINK_RE.match(line)
            if m:
                entry_url = m.group(2)
                if not entry_url.startswith("http"):
                    entry_url = urljoin(base_url, entry_url)
                idx.entries.setdefault(current_section, []).append(
                    LlmsEntry(
                        title=m.group(1),
                        url=entry_url,
                        description=(m.group(3) or "").strip(),
                    )
                )

    return idx


async def discover_llms_txt(docs_url: str, fetcher: DocFetcher) -> Optional[LlmsIndex]:
    """Probe standard llms.txt locations for *docs_url*.

    Tries /llms.txt relative to the docs root and the domain root.
    Returns a parsed :class:`LlmsIndex` on success, None if not found.
    """
    parsed = urlparse(docs_url)
    base = f"{parsed.scheme}://{parsed.netloc}"

    candidates: list[str] = list(dict.fromkeys([
        urljoin(docs_url, "/llms.txt"),
        f"{base}/llms.txt",
        urljoin(docs_url.rstrip("/") + "/", "llms.txt"),
    ]))

    for url in candidates:
        try:
            result = await fetcher.fetch(url)
            txt = result.content.strip()
            # Validate: must look like llms.txt (starts with # heading or > description)
            if txt.startswith("#") or re.search(r"^>", txt, re.MULTILINE):
                idx = parse_llms_txt(txt, url)
                # Probe for companion llms-full.txt (single-file dump)
                full_url = url.replace("llms.txt", "llms-full.txt")
                try:
                    await fetcher.fetch(full_url)
                    idx.full_url = full_url
                except Exception:
                    pass
                return idx
        except Exception:
            continue

    return None
