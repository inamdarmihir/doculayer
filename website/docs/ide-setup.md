---
sidebar_position: 3
---

# IDE Setup

The `doculayer setup` command auto-detects your IDE and writes the MCP config without any manual editing.

## Auto-detect (recommended)

```bash
doculayer setup
```

The wizard detects which IDE you're running and writes the correct config file. **Restart your IDE** after setup and the four DocuLayer tools appear immediately.

---

## Manual Setup by IDE

### Claude Code

```bash
pip install doculayer && claude mcp add doculayer -- doculayer mcp
```

Restart Claude Code. Tools are live.

---

### Cursor

```bash
doculayer setup --ide cursor
```

Or add manually to `~/.cursor/mcp.json`:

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

---

### Windsurf

```bash
doculayer setup --ide windsurf
```

Or add manually to `~/.codeium/windsurf/mcp_config.json` with the same JSON block.

---

### VS Code (with MCP support)

```bash
doculayer setup --ide vscode
```

Or add to your VS Code `settings.json`:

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

---

### Zed

```bash
doculayer setup --ide zed
```

Or add to `~/.config/zed/settings.json` (macOS/Linux) / `%APPDATA%\Zed\settings.json` (Windows):

```json
{
  "context_servers": {
    "doculayer": {
      "command": { "path": "doculayer", "args": ["mcp"] }
    }
  }
}
```

---

### All IDEs at once

```bash
doculayer setup --all-ides
```

---

## After Setup

Once your IDE restarts you can verify by asking your agent:

> "Use doculayer_sources to list available documentation packages."

The agent should immediately call the tool and return the source list — no hallucination, verbatim from the running server.
