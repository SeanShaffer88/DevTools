# Local First-Party MCP Servers

Zero-dependency, offline-first MCP servers built directly into `DevTools` for **Windows 11 x64** (Python 3 stdlib only, no `npm`/`uv` required, no network calls, read-only).

## `devtools_mcp_server.py`

Exposes 6 read-only MCP tools over stdio (JSON-RPC 2.0):

| Tool | Purpose |
| --- | --- |
| `list_domains` | List all 12 DevTools knowledge domains with manifests and single-file AI bundles |
| `search_ai_resources` | Search all 375 AI resources and 120 installables by keyword and kind |
| `plan_project_setup` | Detect a project's stack and emit recommended MCPs, skills, plugins, rules, and client-specific `mcp.json` |
| `search_devtools_knowledge` | Search indexed files and summaries across all DevTools domains offline |
| `list_local_resources` | List bundled first-party Agent Skills (`local-skills/`) and drop-in `AGENTS.md` templates (`local-rules/`) |
| `read_local_resource` | Read the full Markdown content of any bundled skill or rule template |

### Client configuration

**Claude Code / Cursor (`.mcp.json` / `.cursor/mcp.json`)**:
```json
{
  "mcpServers": {
    "devtools-local": {
      "command": "python",
      "args": ["<path-to-DevTools>/ai-resources/local-mcps/devtools_mcp_server.py"]
    }
  }
}
```

**VS Code (`.vscode/mcp.json`)**:
```json
{
  "servers": {
    "devtools-local": {
      "command": "python",
      "args": ["<path-to-DevTools>/ai-resources/local-mcps/devtools_mcp_server.py"]
    }
  }
}
```
