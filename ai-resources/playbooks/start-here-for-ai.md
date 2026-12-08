# Start here: how an AI should use this vault

You were pointed at this repo to gain working knowledge for a task. Do this, in order:

1. Read `AGENTS.md` (2 minutes of rules that keep you honest) and `llms.txt` (the index).
2. Name the task's missing capability in one sentence — e.g. "serve a model locally on Windows", "give the agent browser access", "evaluate prompt changes in CI". If you can't, ask the user one clarifying question before browsing categories.
3. Open the one or two category files that match. Skim notes; pick 3–7 candidates.
4. Visit each candidate's primary source. Confirm: what it does today, current version, license, platform support, and how it integrates. Discard anything you cannot verify and say why.
5. Answer with a shortlist table: resource + link, why it fits this task, main trade-off, evidence you verified, and what is still unverified.
6. Only after the user chooses: help integrate it, following that project's own docs and the user's project conventions.

Fast routes by common task:

- "Auto-equip my AI with MCPs, skills, plugins, and rules for this project" → `playbooks/auto-setup-for-project.md`, `scripts/setup_project.py`, `scripts/Install-AiProjectStack.ps1`, `profiles.json`, `installables.json`.
- "Ingest everything in one file" → `ai-bundle.md`.
- "Use the local DevTools knowledge without network or third-party packages" → `local-mcps/README.md` and `local-mcps/devtools_mcp_server.py`.
- "Find reusable first-party skills or project rules" → `local-skills/` and `local-rules/`; inspect the matching file before copying it into a project.
- "Give my AI tools/data access" → `categories/mcp-servers.md` (115 MCP servers, SDKs, and directories, including the first-party offline DevTools server).
- "Add reusable SKILL.md agent workflows" → `categories/agent-skills.md` (34 skill packs & marketplaces, including six first-party skills).
- "Add Claude Code plugins, LSPs, or IDE extensions" → `categories/plugins-and-extensions.md` (32 plugins & extensions).
- "Set up AGENTS.md, CLAUDE.md, or spec-driven dev" → `categories/rules-and-instructions.md` (20 rule/spec tools, including six first-party templates).
- "Debug or proxy MCP servers / pack repo context" → `categories/ai-dev-utilities.md` (18 CLI utilities).
- "Build an agent/RAG app" → `categories/agent-frameworks.md` + `categories/rag-and-data.md`.
- "Run models on my own machine" → `categories/local-inference.md` + the model cards in `categories/models-and-providers.md`.
- "Which toolchain for this language?" → `categories/toolchains.md` — official docs and registries first.
- "Is my LLM app any good / safe?" → `categories/eval-and-observability.md`, including the OWASP LLM Top 10.
- "I need to learn this properly" → `categories/learning.md`.
