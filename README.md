<div align="center">

```
  ██████╗  ██████╗  ██████╗██╗   ██╗██╗      █████╗ ██╗   ██╗███████╗██████╗
  ██╔══██╗██╔═══██╗██╔════╝██║   ██║██║     ██╔══██╗╚██╗ ██╔╝██╔════╝██╔══██╗
  ██║  ██║██║   ██║██║     ██║   ██║██║     ███████║ ╚████╔╝ █████╗  ██████╔╝
  ██║  ██║██║   ██║██║     ██║   ██║██║     ██╔══██║  ╚██╔╝  ██╔══╝  ██╔══██╗
  ██████╔╝╚██████╔╝╚██████╗╚██████╔╝███████╗██║  ██║   ██║   ███████╗██║  ██║
  ╚═════╝  ╚═════╝  ╚═════╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝   ╚═╝   ╚══════╝╚═╝  ╚═╝
                    The live documentation layer for AI agents
```

**Live docs · No hallucination · No disk storage · MCP + library + CLI**

[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-compatible-green.svg)](https://modelcontextprotocol.io)

</div>

---

AI agents hallucinate APIs.  
Not because they're broken — because their training data is stale.  
A function signature that changed six months ago, a parameter that was renamed, a new method that didn't exist at training time — the model confidently fabricates the old behavior.

**DocuLayer fixes this.** It sits between your agent and the real documentation, fetching live content on demand, returning verbatim text with source attribution, and never generating a single word.

```
 Your agent  (Claude, Cursor, Codex, any MCP client…)
     │   "what parameters does httpx.AsyncClient.get() take?"
     ▼
 ┌──────────────────────────────────────────────────────────────┐
 │  DocuLayer                                                   │
 │  ──────────────────────────────────────────────────────────  │
 │  resolve_identifier  →  shortcut table / PyPI / npm         │
 │                                                              │
 │  discover_llms_txt   →  targeted page index (when present)  │
 │       keyword score entries  →  fetch only relevant pages   │
 │                                                              │
 │  DocParser  (HTML → Markdown, heading split)                │
 │  DocSearcher  (BM25 — no ML, no embeddings, no network)     │
 │                                                              │
 │  TTLCache  (in-memory only — zero disk writes)              │
 └──────────────────────────────────────────────────────────────┘
     │   verbatim section + source URL + "fetched 3s ago (live)"
     ▼
 LLM  —  reads real docs, answers correctly
```

## What it does

- **MCP server** — `doculayer_search`, `doculayer_fetch`, `doculayer_symbol`, `doculayer_sources` for any MCP client (Claude, Cursor, Codex, …)
- **Library** — `await search("query", "fastapi")` / `await fetch("httpx", section="AsyncClient")` inline in any Python app
- **CLI** — `doculayer search "streaming responses" --source nextjs`
- **llms.txt-first** — uses the [llms.txt](https://llmstxt.org) index when present to fetch only the 1-3 pages most relevant to the query, not the whole docs site
- **Zero hallucination** — every byte returned is verbatim from the fetched URL; attribution header on every response; never generates text
- **Zero disk storage** — content lives in a process-local TTL cache; no database, no files, no persistence across restarts

## Install

**Claude Code** — install and wire up MCP in one shot:

```bash
pip install doculayer && claude mcp add doculayer -- doculayer mcp
```

That's it. Restart Claude Code and `doculayer_search`, `doculayer_fetch`, `doculayer_symbol`, and `doculayer_sources` are live.

**Everywhere else** — install the package, then point your MCP client at it:

```bash
pip install doculayer
```

MCP config (paste into `claude_desktop_config.json` or your client's equivalent):

```json
{
  "mcpServers": {
    "doculayer": {
      "command": "doculayer",
      "args": ["mcp"]
    }
  }
}
```

Requires Python 3.10+.

**Library:**

```python
import asyncio
from doculayer import search, fetch

# Search live docs — returns verbatim sections with source attribution
results = asyncio.run(search("dependency injection", "fastapi"))
for r in results:
    print(r.score, r.section.title)
    print(r.section.source_url)     # "https://fastapi.tiangolo.com/tutorial/..."
    print(r.section.fetched_at)     # Unix timestamp — the live fetch time
    print(r.section.content)        # verbatim Markdown from the real docs

# Fetch a specific section
content = asyncio.run(fetch("httpx", section="AsyncClient"))
print(content)
# > **Source**: https://www.python-httpx.org/...
# > **Fetched**: 2s ago (live)
#
# ## AsyncClient
# ...verbatim text...
```

## MCP tools

| Tool | What it does |
|---|---|
| `doculayer_search(query, source, max_results=5)` | BM25 search across live doc sections. Returns verbatim content ranked by relevance. |
| `doculayer_fetch(source, section=None)` | Fetch a whole page or a named heading. Use `section=` to target large pages. |
| `doculayer_symbol(symbol, source=None)` | Look up a function, class, or method. Source auto-inferred from dotted prefix. |
| `doculayer_sources()` | List known sources, identifier formats, and live cache stats. |

Every response includes:
```
> **Source**: https://docs.pydantic.dev/latest/concepts/validators/
> **Fetched**: 4s ago (live)
```

No generated text ever appears in a response.

## Supported identifier formats

| Format | Example | Resolves via |
|---|---|---|
| bare name | `fastapi` | shortcut table → PyPI → npm |
| `pypi:` | `pypi:httpx` | PyPI JSON API |
| `npm:` | `npm:react` | npm registry |
| `gh:` | `gh:owner/repo` | GitHub URL |
| direct URL | `https://docs.example.com` | passthrough |

## Packages with llms.txt (fastest access)

These packages publish an [llms.txt](https://llmstxt.org) index that DocuLayer uses to fetch only the pages relevant to your query — instead of the whole docs site.

`anthropic` · `astro` · `fastapi` · `httpx` · `langchain` · `nextjs` · `openai` · `pydantic` · `react` · `shadcn` · `supabase` · `svelte` · `tailwindcss` · `vite` · `vue`

Any package without llms.txt falls back to HTML parsing of the root docs page. You can also pass a direct URL — DocuLayer probes for llms.txt automatically.

## How it works

```
1. resolve_identifier("pydantic")
        │
        ▼  shortcut table hit → https://docs.pydantic.dev
        
2. discover_llms_txt("https://docs.pydantic.dev")
        │
        ▼  fetches /llms.txt → 88 indexed entries
        
3. _candidate_urls("field validators")
        │
        ▼  keyword-score each entry → top 3 pages
           ["concepts/validators/", "api/validators/", "concepts/models/"]
        
4. DocFetcher.fetch(url) × 3   (parallel, TTLCache checked first)
        │
        ▼  raw HTML → markdownify → DocParser → list[DocSection]
        
5. DocSearcher(all_sections).search("field validators", top_k=5)
        │
        ▼  BM25Okapi scores → ranked SearchResult list
        
6. Return verbatim section content + source URL + fetch timestamp
```

**No embeddings. No vector store. No ML inference. No generated text.**

## Storage guarantee

DocuLayer **never writes to disk**.

- All fetched pages go into a `TTLCache[FetchResult]` in process memory.
- Cache entries expire after `DOCULAYER_CACHE_TTL` seconds (default: 1 hour).
- On process restart, the cache is empty — nothing persisted.
- This makes it safe for privacy-sensitive environments and means docs can never go stale past the TTL.

## Configuration

All settings are environment variables:

| Variable | Default | Description |
|---|---|---|
| `DOCULAYER_CACHE_TTL` | `3600` | Cache entry lifetime in seconds |
| `DOCULAYER_MAX_CACHE` | `256` | Max cached pages (oldest evicted on overflow) |
| `DOCULAYER_FETCH_TIMEOUT` | `12.0` | HTTP timeout per request |
| `DOCULAYER_MAX_BYTES` | `524288` | Max page size (512 KB) |
| `DOCULAYER_MAX_WORDS` | `400` | Max words per returned section |

## Compared to RAG

| | RAG | DocuLayer |
|---|---|---|
| Storage | Vector DB required | None — in-memory TTL only |
| Freshness | Depends on indexing schedule | Always live (TTL-bounded) |
| Accuracy | Semantic similarity | Verbatim text from source |
| Setup | Embedding model + DB + ingestion pipeline | `pip install doculayer` |
| Hallucination risk | Embedding drift, chunking artifacts | Zero — no generated text |

## Why not just give the agent a URL?

You could. But:
- The agent still has to know _which_ URL. For a library with 200 pages, it guesses.
- The agent will fetch the whole page and summarize it — that's generation, which means drift.
- DocuLayer uses llms.txt to fetch only the 1-3 pages most likely to answer the query, then returns the relevant section verbatim. The agent reads real documentation, not a paraphrase of it.

## Contributing

```bash
git clone https://github.com/inamdarmihir/doculayer
cd doculayer
pip install -e ".[dev]"
pytest
```

## License

Apache 2.0 — see [LICENSE](LICENSE).
