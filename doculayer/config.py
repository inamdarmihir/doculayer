"""DocuLayer configuration.

All settings read from environment variables with sane defaults.
No config files — no disk reads.
"""

from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass
class DocuLayerConfig:
    # ── cache (in-memory only; no disk persistence) ──────────────────────────
    cache_ttl: int      = int(os.getenv("DOCULAYER_CACHE_TTL",   "3600"))  # seconds
    max_cache_size: int = int(os.getenv("DOCULAYER_MAX_CACHE",   "256"))   # entries

    # ── HTTP fetch ────────────────────────────────────────────────────────────
    fetch_timeout: float  = float(os.getenv("DOCULAYER_FETCH_TIMEOUT", "12.0"))
    max_fetch_bytes: int  = int(os.getenv("DOCULAYER_MAX_BYTES",  str(512 * 1024)))

    # ── output shaping ────────────────────────────────────────────────────────
    max_section_words: int = int(os.getenv("DOCULAYER_MAX_WORDS", "400"))


_default = DocuLayerConfig()


def get_config() -> DocuLayerConfig:
    return _default
