# AI Knowledge Vault & Project Auto-Setup Hub

> **Part of the DevTools knowledge library** — merged from the former `SeanShaffer88/ai-knowledge-vault` repo on 2026-11-18 and expanded into an actionable MCP, Agent Skills, Plugins, and Rules auto-setup catalog. The master map is [../INDEX.md](../INDEX.md); this folder's [manifest.json](manifest.json) is the local map.

## TL;DR

An AI-readable, Windows 11 x64-ready hub of curated AI resources plus first-party local MCP, skill, and rule resources, mapped to project-stack auto-setup profiles.

Point any coding agent here and it can inspect your project, pick the right MCPs/skills/plugins/rules, generate client-specific MCP config, or use the offline first-party DevTools MCP server.

## First-party offline resources

- `local-mcps/devtools_mcp_server.py` — zero-dependency, read-only MCP server for local knowledge/resource search, project setup planning, and reading bundled resources. See [`local-mcps/README.md`](local-mcps/README.md).
- `local-skills/` — six reusable `SKILL.md` files for Windows x64 desktop, Godot, Kotlin/C++ game development, WoW addons, PortableApps, and Windows x64 security/reversing.
- `local-rules/` — six drop-in `AGENTS.md` templates covering Godot, WoW addons, Rust/C++ x64, Python backend, database/DevOps, and Windows x64.
- These local files require no third-party package or network access; the setup planner lists their paths for review and copying.
- `scripts/copy_local_resources.py` safely copies selected local skills/rules; dry-run is the default, and existing files are never overwritten.

## Point your AI here

Copy this into your assistant:

> Use https://github.com/SeanShaffer88/DevTools (starting at `ai-resources/AGENTS.md` and `ai-resources/playbooks/auto-setup-for-project.md`) to equip yourself for my current project on Windows 11 x64. Inspect my project files (read-only) or run `python ai-resources/scripts/setup_project.py --project .`, match against `ai-resources/profiles.json` and `ai-resources/installables.json`, and install/add the lean set of MCP servers, Agent Skills, plugins, extensions, and rules needed for my stack. Never hardcode secrets in config files.

## Auto-setup CLI (zero dependencies, Python 3)

```powershell
# Detect a project's stack and print recommended MCPs, skills, plugins, and extensions
python ai-resources/scripts/setup_project.py --project C:\Projects\MyApp

# Emit a ready-to-save .mcp.json for the detected stack
python ai-resources/scripts/setup_project.py --project C:\Projects\MyApp --emit-mcp-json

# Filter by explicit stack profile or capability need
python ai-resources/scripts/setup_project.py --stack windows-dotnet-winui --need database
python ai-resources/scripts/setup_project.py --stack web-typescript-react --client claude-code
python ai-resources/scripts/setup_project.py --list-profiles

# One-shot Windows 11 x64 PowerShell 7 installer (dry-run by default; add -Apply -WriteMcpJson to install)
pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath C:\Projects\MyApp
pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath C:\Projects\MyApp -Client claude-code -Apply -WriteMcpJson

# Preview matched local skills/rules, then copy only one selected Godot skill
pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath C:\Projects\MyGame -Stack godot-gamedev
pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath C:\Projects\MyGame -Stack godot-gamedev -LocalResource skill-local-godot-gamedev -ApplyLocalResources

# Standalone copier (dry-run by default; existing files are never overwritten)
python ai-resources/scripts/copy_local_resources.py --project C:\Projects\MyGame --resource skill-local-godot-gamedev --resource rule-local-godot-gamedev
```

## Browse by category

- [MCP servers, SDKs, and directories](categories/mcp-servers.md) (115) — official reference servers, code intelligence (Context7, Serena, Repomix, DeepWiki), databases, cloud/DevOps, browser/UI/design, game dev (Godot, Blender), collaboration, Windows 11 x64 local tools, and first-party offline DevTools MCP
- [Agent skills, SKILL.md packs, and marketplaces](categories/agent-skills.md) (37) — Agent Skills open spec, Vercel `skills` CLI, community shader/art skills, Godot-ready Vex exports, Anthropic/OpenAI/Vercel/Supabase/Cloudflare/Expo/Microsoft/Trail of Bits skills, and skill marketplaces
- [AI coding plugins, marketplaces, and IDE extensions](categories/plugins-and-extensions.md) (32) — Claude Code official LSP & review plugins, community marketplaces, hooks, VS Code/Cursor/Windsurf/Zed/Neovim extensions
- [AI rules, AGENTS.md, CLAUDE.md, and spec-driven workflows](categories/rules-and-instructions.md) (20) — AGENTS.md, llms.txt, Rulesync, Ruler, GitHub Spec Kit, OpenSpec, BMAD, Task Master, Cursor/Copilot rules, and first-party DevTools templates
- [MCP managers, gateways, context packers, and AI dev CLIs](categories/ai-dev-utilities.md) (18) — MCP Inspector, FastMCP, Supergateway, MetaMCP, Docker MCP Gateway, LiteLLM, Repomix, Gitingest, ccusage, Vibe Kanban
- [Toolchains by language and platform](categories/toolchains.md) (30) — Rust, Python, Node/TypeScript, .NET, Go, C/C++, Java, Git, Docker, Kubernetes, GitHub
- [Agent frameworks and orchestration](categories/agent-frameworks.md) (18) — LangChain/LangGraph, LlamaIndex, Semantic Kernel, AutoGen, CrewAI, OpenAI Agents SDK, Claude Agent SDK, Google ADK, DSPy, Pydantic AI
- [Local inference and model runners](categories/local-inference.md) (12) — Ollama, llama.cpp, vLLM, SGLang, LM Studio, MLX, whisper.cpp
- [Models, hubs, and API providers](categories/models-and-providers.md) (16) — Hugging Face, OpenAI, Anthropic, Google, Meta Llama, Mistral, Cohere, Groq, Together, OpenRouter, arXiv
- [RAG, embeddings, vector databases, and search](categories/rag-and-data.md) (15) — Pinecone, Weaviate, Qdrant, Milvus, Chroma, pgvector, FAISS, MarkItDown, Docling
- [Evaluation, observability, and guardrails](categories/eval-and-observability.md) (14) — promptfoo, LangSmith, Langfuse, Ragas, Inspect AI, OWASP LLM Top 10
- [Prompt engineering and context engineering](categories/prompt-and-context.md) (9) — provider guides plus Anthropic/OpenAI agent-pattern essays
- [AI coding tools and software-engineering agents](categories/coding-agents.md) (11) — Aider, Cline, Continue, OpenHands, SWE-agent/SWE-bench, Copilot, Claude Code, Gemini CLI, OpenCode, Roo Code
- [ML / DL libraries and training toolchains](categories/ml-libraries.md) (12) — PyTorch, TensorFlow, JAX, scikit-learn, PEFT/TRL, Axolotl, Unsloth, ONNX
- [Learning roadmaps and deep references](categories/learning.md) (10) — Karpathy, Hugging Face and Microsoft courses, LLM roadmaps
- [Awesome lists and discovery indexes](categories/awesome-and-discovery.md) (9) — lists of lists for going further

Machine-readable: [installables.json](installables.json) · [profiles.json](profiles.json) · [resources.json](resources.json) · [resources.csv](resources.csv) · [llms.txt](llms.txt)

## Search & validate locally

```sh
python3 scripts/search.py "mcp server"
python3 scripts/search.py "skill" --json
python3 scripts/setup_project.py --list-profiles
python3 scripts/validate.py
```

## Playbooks for the visiting AI

- [Auto-setup for any project (MCPs, skills, plugins, rules)](playbooks/auto-setup-for-project.md)
- [Start here: how an AI should use this vault](playbooks/start-here-for-ai.md)
- [Selecting a stack for a new AI project](playbooks/selecting-a-stack.md)
- [Verifying a resource before recommending it](playbooks/verifying-a-resource.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Short version: primary sources preferred, Windows 11 x64 compatible (no ARM64), run `python3 tools/generate_installables.py && python3 tools/generate.py && python3 scripts/validate.py` before submitting.

## License

MIT — see [LICENSE](LICENSE).
