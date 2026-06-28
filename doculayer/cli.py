"""DocuLayer CLI.

Usage
-----
  doculayer setup                      # auto-detect IDE and install MCP server
  doculayer search "dependency injection" --source fastapi
  doculayer fetch httpx --section AsyncClient
  doculayer resolve pydantic
  doculayer sources
  doculayer mcp          # start MCP server on stdio
"""

from __future__ import annotations

import asyncio
import sys

import click

from . import fetch as _fetch
from . import search as _search
from .setup_wizard import setup as _setup_cmd
from .sources.registry import resolve_identifier


@click.group()
@click.version_option(package_name="doculayer")
def main() -> None:
    """DocuLayer: live documentation access for AI agents."""



main.add_command(_setup_cmd)

# ── search ─────────────────────────────────────────────────────────────────────

@main.command()
@click.argument("query")
@click.option("--source", "-s", required=True, help="Package name or URL to search")
@click.option("--results", "-n", default=3, show_default=True, help="Max results")
def search(query: str, source: str, results: int) -> None:
    """Search QUERY in live documentation for SOURCE."""

    async def _run() -> None:
        try:
            hits = await _search(query, source, top_k=results)
        except ValueError as e:
            click.echo(str(e), err=True)
            sys.exit(1)

        if not hits:
            click.echo(f"No results for '{query}' in {source}.", err=True)
            sys.exit(1)

        for i, r in enumerate(hits, 1):
            click.echo(f"\n{'─' * 60}")
            click.echo(f"  {i}. {r.section.title}  (score {r.score:.2f})")
            click.echo(f"     {r.section.source_url}")
            click.echo(f"{'─' * 60}")
            click.echo(r.section.trimmed(200))

    asyncio.run(_run())


# ── fetch ──────────────────────────────────────────────────────────────────────

@main.command()
@click.argument("identifier")
@click.option("--section", "-S", default=None, help="Section heading to extract")
def fetch(identifier: str, section: str | None) -> None:
    """Fetch documentation for IDENTIFIER."""

    async def _run() -> None:
        try:
            content = await _fetch(identifier, section=section)
        except ValueError as e:
            click.echo(str(e), err=True)
            sys.exit(1)
        click.echo(content)

    asyncio.run(_run())


# ── resolve ────────────────────────────────────────────────────────────────────

@main.command()
@click.argument("identifier")
def resolve(identifier: str) -> None:
    """Print the resolved documentation URL for IDENTIFIER."""

    async def _run() -> None:
        url = await resolve_identifier(identifier)
        if url:
            click.echo(url)
        else:
            click.echo(f"Cannot resolve: {identifier}", err=True)
            sys.exit(1)

    asyncio.run(_run())


# ── sources ────────────────────────────────────────────────────────────────────

@main.command()
def sources() -> None:
    """List packages with built-in llms.txt support."""
    from .sources.registry import KNOWN_LLMS_TXT, KNOWN_URLS

    click.echo("Packages with llms.txt support (fast targeted access):")
    for name in sorted(KNOWN_LLMS_TXT):
        click.echo(f"  {name}")
    if KNOWN_URLS:
        click.echo()
        click.echo("Packages with direct URL shortcuts:")
        for name, url in sorted(KNOWN_URLS.items()):
            click.echo(f"  {name:<16} {url}")
    click.echo()
    click.echo("Identifier formats:  bare-name · pypi: · npm: · gh: · https://")


# ── mcp ────────────────────────────────────────────────────────────────────────

@main.command("mcp")
def mcp_serve() -> None:
    """Start DocuLayer as an MCP server (stdio transport)."""
    from .mcp_server import main as _mcp_main

    _mcp_main()


if __name__ == "__main__":
    main()
