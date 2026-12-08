# MCP managers, gateways, context packers, and AI dev CLIs

Supporting CLI tools that make running, debugging, routing, and packaging MCP servers, LLM APIs, and codebases reliable on Windows 11 x64.

**18 resources.**

- **[MCP Inspector (Official)](https://github.com/modelcontextprotocol/inspector)** — _Official CLI / UI._ Interactive web UI (`npx @modelcontextprotocol/inspector`) for testing, debugging, and validating any MCP server's tools, resources, and prompts.
- **[FastMCP (jlowin)](https://github.com/jlowin/fastmcp)** — _Python framework._ Batteries-included Python framework for rapidly building, composing, proxying, and testing MCP servers and clients.
- **[Supergateway](https://github.com/supercorp-ai/supergateway)** — _Bridge CLI._ Bridges stdio MCP servers to SSE / Streamable HTTP (and vice versa) with one `npx -y supergateway` command.
- **[mcp-proxy](https://github.com/sparfenyuk/mcp-proxy)** — _Bridge CLI._ Lightweight Python proxy converting between stdio and SSE/HTTP MCP transports.
- **[MetaMCP](https://github.com/metatool-ai/metamcp)** — _MCP aggregator._ Unified MCP proxy and middleware manager aggregating multiple MCP servers behind one endpoint with namespacing.
- **[1MCP Agent](https://github.com/1mcp-app/agent)** — _MCP aggregator._ Single-endpoint MCP multiplexer aggregating multiple local and remote MCP servers for any client.
- **[mcp-get](https://github.com/michaellatman/mcp-get)** — _CLI manager._ Command-line registry and installer (`npx @michaellatman/mcp-get`) for discovering and installing MCP servers.
- **[LiteLLM](https://github.com/BerriAI/litellm)** — _LLM gateway / SDK._ Unified OpenAI-compatible proxy and Python SDK routing 100+ LLM providers with budgets, fallbacks, and logging.
- **[Portkey AI Gateway](https://github.com/Portkey-AI/gateway)** — _LLM gateway._ Fast TypeScript AI gateway with retries, fallbacks, caching, guardrails, and virtual keys.
- **[Helicone](https://github.com/Helicone/helicone)** — _LLM proxy / observability._ Open-source proxy-based observability, caching, rate limiting, and cost tracking for LLM APIs.
- **[Gitingest](https://github.com/coderamp-labs/gitingest)** — _Context packer._ Turns any Git repository or local directory into a clean, token-counted prompt digest.
- **[code2prompt](https://github.com/mufeedvh/code2prompt)** — _Context packer (Rust)._ Fast Rust CLI converting codebases into templated LLM prompts with glob filtering and token counts.
- **[ccusage](https://github.com/ryoppippi/ccusage)** — _CLI utility._ Analyzes local Claude Code JSONL usage logs to report daily/session token counts and costs.
- **[llama-swap](https://github.com/mostlygeek/llama-swap)** — _Local model router._ Transparent OpenAI-compatible proxy that hot-swaps local llama.cpp models on demand without wasting VRAM.
- **[Vibe Kanban](https://github.com/BloopAI/vibe-kanban)** — _Agent orchestrator._ Kanban board for orchestrating multiple parallel coding agents (Claude Code, Codex, Gemini CLI) in isolated git worktrees.
- **[Daytona](https://github.com/daytonaio/daytona)** — _Sandbox platform._ Elastic, secure code-execution sandboxes designed for AI-generated code and coding agents.
- **[Modal](https://modal.com/docs)** — _Cloud compute / sandboxes._ Serverless Python cloud compute and fast sandbox containers for AI workloads and GPU inference.
- **[UTCP (Universal Tool Calling Protocol)](https://github.com/universal-tool-calling-protocol/utcp)** — _Protocol / SDK._ Lightweight direct tool-calling specification for calling native HTTP/CLI/gRPC tools without wrapper servers.

_Part of [AI Knowledge Vault](../README.md). Verify every resource at its primary source before relying on it._
