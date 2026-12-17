# Auto-Setup Playbook: Equipping an AI for Any Project

Use this playbook when the user points you at `SeanShaffer88/DevTools` and wants you to add/install the MCP servers, Agent Skills, plugins, IDE extensions, and rules needed for their current project.

All local install commands target **Windows 11 x64** (no ARM64 assumptions).

## Step 1 — Detect the project stack (read-only)

If you have local Python 3 access to `DevTools`:

```powershell
python ai-resources/scripts/setup_project.py --project "<path-to-target-project>"
```

Or generate a ready-to-save `.mcp.json` directly:

```powershell
python ai-resources/scripts/setup_project.py --project "<path-to-target-project>" --emit-mcp-json
```

Or filter by explicit stack/capability without scanning a folder:

```powershell
python ai-resources/scripts/setup_project.py --stack windows-dotnet-winui --need database
python ai-resources/scripts/setup_project.py --stack web-typescript-react --client claude-code
python ai-resources/scripts/setup_project.py --list-profiles
```

### One-shot Windows 11 x64 installer (PowerShell 7)

Preview the exact plan (dry-run by default):

```powershell
pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath "<path-to-target-project>"
```

Install matched MCP servers, Agent Skills, Claude Code plugins, VS Code extensions, and write `.mcp.json` in one shot:

```powershell
pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath "<path-to-target-project>" -Client claude-code -Apply -WriteMcpJson
```

Use `-Client cursor` or `-Client vscode` to write `.cursor\mcp.json` or `.vscode\mcp.json` instead (existing entries are preserved unless `-OverwriteMcpJson` is passed).

### Copy first-party skills and rules safely

The installer previews matched first-party local files without changing the project. To copy only these files, use `-ApplyLocalResources` (not `-Apply`); this does not run third-party installers or write MCP configuration. It copies skills to `.agents/skills/<skill-id>/SKILL.md` and rule templates to `.agents/rules/DevTools/`. Existing files are skipped, never overwritten. Rule templates are not merged into or substituted for an existing `AGENTS.md`.

```powershell
# Preview the local files matched to the Godot profile
pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath "<path-to-target-project>" -Stack godot-gamedev

# Copy one matched skill only; no external installer commands run
pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath "<path-to-target-project>" -Stack godot-gamedev -LocalResource skill-local-godot-gamedev -ApplyLocalResources

# Standalone helper: dry-run by default; repeat --resource to select multiple files
python ai-resources/scripts/copy_local_resources.py --project "<path-to-target-project>" --resource skill-local-godot-gamedev --resource rule-local-godot-gamedev
```

If you only have web/GitHub access (no local clone):
1. Read `ai-resources/profiles.json` and match the target project's files (`package.json`, `*.csproj`, `Cargo.toml`, `pyproject.toml`, `project.godot`, `pubspec.yaml`, `*.toc`, `Dockerfile`, etc.) to 1–3 profiles plus `universal-core`.
2. Look up the matched IDs in `ai-resources/installables.json` for exact commands, `.mcp.json` blocks, and required environment variable names.
3. For specialized needs beyond the starter profiles, browse `ai-resources/categories/mcp-servers.md`, `categories/agent-skills.md`, `categories/plugins-and-extensions.md`, `categories/rules-and-instructions.md`, and `categories/ai-dev-utilities.md`.

## Step 2 — Present a lean shortlist (don't bloat context)

Too many MCP servers waste context window tokens and slow down tool selection. Pick:
- **3–6 MCP servers** directly matched to the project's active stack and current task
- **1–3 Agent Skill packs** (`npx skills add ...`)
- **1–2 LSP / review plugins** matching the project's primary language(s)
- **Relevant VS Code / Cursor extensions** if the user is working in an IDE

## Step 3 — Install for the user's AI client

### Claude Code
```powershell
# Add MCP servers (example for a Windows/.NET or Web project)
claude mcp add context7 -- npx -y @upstash/context7-mcp
claude mcp add --transport http microsoft-learn https://learn.microsoft.com/api/mcp

# Add official LSP & review plugins
claude plugin install csharp-lsp@claude-plugins-official
claude plugin install security-guidance@claude-plugins-official

# Add Agent Skills
npx skills add obra/superpowers
```

### Cursor / VS Code / Windsurf / Cline / Roo Code
- Write the emitted `mcpServers` JSON into `.mcp.json` (project root), `.cursor/mcp.json`, or `.vscode/mcp.json`.
- Install Agent Skills with `npx skills add <owner/repo>` (auto-detects installed agents).
- Install VS Code extensions with `code --install-extension <publisher.extension>`.

### Cross-Agent Rules Sync
If the user works across multiple AI tools (Claude Code + Cursor + Codex + Copilot), initialize `npx -y rulesync init` or `npx -y @intellectronica/ruler apply` so one set of project rules stays in sync everywhere.

## Step 4 — Security & credential hygiene

- Verify package names, maintainers, and scopes before installing any third-party MCP server or plugin.
- Never hardcode API keys, tokens, or database connection strings inside `.mcp.json` or repo files — reference environment variable placeholders (`${GITHUB_PERSONAL_ACCESS_TOKEN}`, `${DATABASE_URI}`, etc.) and let the user supply secrets via environment variables or OAuth.
- Prefer read-only / restricted modes for database MCP servers unless writes are explicitly needed.
