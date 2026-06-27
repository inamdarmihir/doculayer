"""Resolve a package identifier to its documentation URL.

Supported forms
---------------
  fastapi              bare name — shortcut table, then PyPI, then npm
  pypi:httpx           explicit PyPI
  npm:react            explicit npm
  gh:owner/repo        GitHub repository
  https://...          passthrough
"""

from __future__ import annotations

from typing import Optional

import httpx


# ── shortcut table: llms.txt hosts ───────────────────────────────────────────
# Key = bare name; value = full llms.txt URL.
# resolve_identifier strips these to the base domain and lets GenericDocSource
# probe for llms.txt at standard paths.

KNOWN_LLMS_TXT: dict[str, str] = {
    "anthropic":    "https://docs.anthropic.com/llms.txt",
    "astro":        "https://docs.astro.build/llms.txt",
    "fastapi":      "https://fastapi.tiangolo.com/llms.txt",
    "httpx":        "https://www.python-httpx.org/llms.txt",
    "langchain":    "https://python.langchain.com/llms.txt",
    "nextjs":       "https://nextjs.org/llms.txt",
    "openai":       "https://platform.openai.com/llms.txt",
    "pydantic":     "https://docs.pydantic.dev/latest/llms.txt",
    "react":        "https://react.dev/llms.txt",
    "shadcn":       "https://ui.shadcn.com/llms.txt",
    "supabase":     "https://supabase.com/docs/llms.txt",
    "svelte":       "https://svelte.dev/llms.txt",
    "tailwindcss":  "https://tailwindcss.com/llms.txt",
    "vite":         "https://vite.dev/llms.txt",
    "vue":          "https://vuejs.org/llms.txt",
}

# ── shortcut table: direct URL sources ────────────────────────────────────────
# Packages without llms.txt — bare name maps to a fetchable URL used as-is.

KNOWN_URLS: dict[str, str] = {
    "ponytail": "https://github.com/DietrichGebert/ponytail",
}

_UA = {"User-Agent": "DocuLayer/1.0 (live-doc-layer)"}


async def resolve_identifier(identifier: str) -> Optional[str]:
    """Return a documentation URL for *identifier*, or None if unresolvable."""
    ident = identifier.strip()

    # Direct URL — passthrough
    if ident.startswith(("http://", "https://")):
        return ident

    # GitHub shorthand
    if ident.startswith("gh:"):
        return f"https://github.com/{ident[3:]}"

    # Explicit registry prefixes
    if ident.startswith("pypi:"):
        return await _from_pypi(ident[5:])
    if ident.startswith("npm:"):
        return await _from_npm(ident[4:])

    lower = ident.lower()

    # Shortcut table for llms.txt hosts → strip to base domain
    if lower in KNOWN_LLMS_TXT:
        from urllib.parse import urlparse
        p = urlparse(KNOWN_LLMS_TXT[lower])
        return f"{p.scheme}://{p.netloc}"

    # Direct URL shortcuts — used as-is
    if lower in KNOWN_URLS:
        return KNOWN_URLS[lower]

    # Unqualified: PyPI first, npm fallback
    return await _from_pypi(ident) or await _from_npm(ident)


# ── registry helpers ──────────────────────────────────────────────────────────

async def _from_pypi(name: str) -> Optional[str]:
    try:
        async with httpx.AsyncClient(timeout=6.0) as c:
            r = await c.get(f"https://pypi.org/pypi/{name}/json", headers=_UA)
            if r.status_code != 200:
                return None
            info = r.json().get("info", {})
            urls = info.get("project_urls") or {}
            # Prefer human-readable docs over VCS repo URLs.
            # Homepage is tried first: many packages set it to the real docs
            # site while Documentation points to a JS-rendered API reference.
            for key in ("Homepage", "Documentation", "Docs", "Home"):
                v = urls.get(key, "")
                if v and not _is_vcs_url(v):
                    return v
            # Fallback: any URL including VCS
            for key in ("Homepage", "Documentation", "Docs", "Home"):
                if urls.get(key):
                    return urls[key]
            return info.get("home_page") or None
    except Exception:
        return None


def _is_vcs_url(url: str) -> bool:
    """Return True if *url* is a source-code host, not a docs site."""
    return any(h in url for h in ("github.com", "gitlab.com", "bitbucket.org"))


async def _from_npm(name: str) -> Optional[str]:
    try:
        async with httpx.AsyncClient(timeout=6.0) as c:
            r = await c.get(f"https://registry.npmjs.org/{name}", headers=_UA)
            if r.status_code != 200:
                return None
            data = r.json()
            latest = data.get("dist-tags", {}).get("latest", "")
            if latest:
                hp = data.get("versions", {}).get(latest, {}).get("homepage")
                if hp:
                    return hp
            return data.get("homepage") or None
    except Exception:
        return None
