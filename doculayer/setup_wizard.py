"""DocuLayer setup wizard.

Detects your IDE / MCP client automatically and installs the DocuLayer MCP
server with zero prompts.  No user interaction required — runs, detects,
writes, done.

Supported clients (checked in priority order)
---------------------------------------------
  Claude Code    — uses the `claude mcp add` CLI (scope: user)
  Cursor         — merges into ~/.cursor/mcp.json
  Windsurf       — merges into ~/.codeium/windsurf/mcp_config.json
  Zed            — merges into ~/.config/zed/settings.json  (macOS/Linux)
                   ~/AppData/Roaming/Zed/settings.json      (Windows)
  VS Code        — merges into the VS Code user settings.json (mcpServers key)
  Claude Desktop — merges into the OS-appropriate claude_desktop_config.json
  Fallback       — prints the JSON block to paste manually
"""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import click

# ── MCP server entry ──────────────────────────────────────────────────────────

_SERVER_NAME = "doculayer"
_SERVER_ENTRY: dict = {
    "command": "doculayer",
    "args": ["mcp"],
}

_SERVER_ENTRY_JSON = json.dumps({"mcpServers": {_SERVER_NAME: _SERVER_ENTRY}}, indent=2)


# ── helpers ───────────────────────────────────────────────────────────────────

def _home() -> Path:
    return Path.home()


def _is_windows() -> bool:
    return platform.system() == "Windows"


def _merge_mcp_json(path: Path, server_name: str, entry: dict) -> None:
    """Merge *entry* into an mcpServers JSON file, creating it if absent."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            data = {}
    else:
        data = {}

    servers = data.setdefault("mcpServers", {})
    servers[server_name] = entry
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _merge_vscode_settings(path: Path, server_name: str, entry: dict) -> None:
    """Merge *entry* into a VS Code settings.json file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            data = {}
    else:
        data = {}

    servers = data.setdefault("mcpServers", {})
    servers[server_name] = entry
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _merge_zed_settings(path: Path, server_name: str, entry: dict) -> None:
    """Merge *entry* into Zed's settings.json under context_servers key."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            data = {}
    else:
        data = {}

    # Zed uses "context_servers" with a slightly different shape
    servers = data.setdefault("context_servers", {})
    servers[server_name] = {
        "command": {"path": entry["command"], "args": entry.get("args", [])},
    }
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _ok(msg: str) -> None:
    click.echo(click.style("  ✓ ", fg="green", bold=True) + msg)


def _info(msg: str) -> None:
    click.echo(click.style("  → ", fg="cyan") + msg)


def _warn(msg: str) -> None:
    click.echo(click.style("  ! ", fg="yellow") + msg)


# ── detection + installation ──────────────────────────────────────────────────

def _try_claude_code() -> Optional[str]:
    """Install via `claude mcp add` (Claude Code CLI).  Returns IDE name or None."""
    if not shutil.which("claude"):
        return None

    result = subprocess.run(
        ["claude", "mcp", "add", "--scope", "user", _SERVER_NAME, "--", "doculayer", "mcp"],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return "Claude Code"

    # Already registered — treat as success
    if "already" in (result.stdout + result.stderr).lower():
        return "Claude Code"

    # claude mcp add failed; fall through to JSON merge
    return None


def _try_cursor() -> Optional[str]:
    """Install into Cursor's mcp.json.  Returns IDE name or None."""
    config = _home() / ".cursor" / "mcp.json"
    # Detect Cursor by config directory existing OR binary on PATH
    if not (config.parent.exists() or shutil.which("cursor")):
        return None

    _merge_mcp_json(config, _SERVER_NAME, _SERVER_ENTRY)
    return "Cursor"


def _try_windsurf() -> Optional[str]:
    """Install into Windsurf's mcp_config.json.  Returns IDE name or None."""
    config = _home() / ".codeium" / "windsurf" / "mcp_config.json"
    if not (config.parent.exists() or shutil.which("windsurf")):
        return None

    _merge_mcp_json(config, _SERVER_NAME, _SERVER_ENTRY)
    return "Windsurf"


def _try_zed() -> Optional[str]:
    """Install into Zed's settings.json.  Returns IDE name or None."""
    if _is_windows():
        config = _home() / "AppData" / "Roaming" / "Zed" / "settings.json"
    else:
        config = _home() / ".config" / "zed" / "settings.json"

    if not (config.parent.exists() or shutil.which("zed")):
        return None

    _merge_zed_settings(config, _SERVER_NAME, _SERVER_ENTRY)
    return "Zed"


def _try_vscode() -> Optional[str]:
    """Install into VS Code's user settings.json.  Returns IDE name or None."""
    if _is_windows():
        config = _home() / "AppData" / "Roaming" / "Code" / "User" / "settings.json"
    elif platform.system() == "Darwin":
        config = _home() / "Library" / "Application Support" / "Code" / "User" / "settings.json"
    else:
        config = _home() / ".config" / "Code" / "User" / "settings.json"

    if not (config.exists() or shutil.which("code")):
        return None

    _merge_vscode_settings(config, _SERVER_NAME, _SERVER_ENTRY)
    return "VS Code"


def _try_claude_desktop() -> Optional[str]:
    """Install into Claude Desktop's config.  Returns IDE name or None."""
    if _is_windows():
        config = _home() / "AppData" / "Roaming" / "Claude" / "claude_desktop_config.json"
    elif platform.system() == "Darwin":
        config = _home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    else:
        config = _home() / ".config" / "claude" / "claude_desktop_config.json"

    if not config.parent.exists():
        return None

    _merge_mcp_json(config, _SERVER_NAME, _SERVER_ENTRY)
    return "Claude Desktop"


# Detection priority: specific CLI tools first, then config-directory presence
_DETECTORS = [
    _try_claude_code,
    _try_cursor,
    _try_windsurf,
    _try_zed,
    _try_vscode,
    _try_claude_desktop,
]


# ── setup command ─────────────────────────────────────────────────────────────

@click.command("setup")
@click.option(
    "--all-ides",
    is_flag=True,
    default=False,
    help="Install into every detected IDE, not just the first.",
)
@click.option(
    "--ide",
    type=click.Choice(
        ["claude-code", "cursor", "windsurf", "zed", "vscode", "claude-desktop"],
        case_sensitive=False,
    ),
    default=None,
    help="Target a specific IDE instead of auto-detecting.",
)
def setup(all_ides: bool, ide: Optional[str]) -> None:
    """Auto-detect your IDE and install the DocuLayer MCP server.

    No prompts — detects, writes config, done.  Restart your IDE afterward.

    \b
    Supported: Claude Code · Cursor · Windsurf · Zed · VS Code · Claude Desktop
    """
    click.echo()
    click.echo(click.style("DocuLayer Setup", bold=True) + click.style("  —  MCP server installer", fg="bright_black"))
    click.echo()

    _IDE_MAP = {
        "claude-code":    _try_claude_code,
        "cursor":         _try_cursor,
        "windsurf":       _try_windsurf,
        "zed":            _try_zed,
        "vscode":         _try_vscode,
        "claude-desktop": _try_claude_desktop,
    }

    if ide:
        detectors = [_IDE_MAP[ide.lower()]]
        _info(f"Targeting {ide} (--ide flag)")
    else:
        detectors = _DETECTORS
        _info("Scanning for installed IDEs…")

    click.echo()
    installed: list[str] = []

    for detector in detectors:
        name = detector()
        if name:
            _ok(f"Installed into {click.style(name, bold=True)}")
            installed.append(name)
            if not all_ides:
                break

    if not installed:
        _warn("No supported IDE detected automatically.")
        click.echo()
        click.echo("  Paste this into your MCP client config:")
        click.echo()
        click.echo(click.style(_SERVER_ENTRY_JSON, fg="cyan"))
        click.echo()
        click.echo("  Then restart your IDE.")
        sys.exit(0)

    click.echo()
    click.echo(
        click.style("  Done. ", fg="green", bold=True)
        + "Restart "
        + (", ".join(installed))
        + " and DocuLayer tools will be available."
    )
    click.echo()
    click.echo(click.style("  Verify with:", fg="bright_black"))
    click.echo("    doculayer sources")
    click.echo()
