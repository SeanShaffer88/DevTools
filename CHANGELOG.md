# Changelog

All notable changes to this repo. The current version is in [`VERSION`](VERSION) and
in `toolkit.json` (`version`); both read **0.7.3**.

## [0.7.3] - 2026-12-08

- Expanded PortableApps guidance for advanced extension points, install-time downloads, community catalogs, and package/license verification.
- Strengthened package validation and scaffolders; added regression coverage for PAL schemas, safe paths, installer downloads, and non-overwriting behavior.

## [0.7.2] - 2026-12-07

- Added Vex's vector-art skill to the Godot profile; its `--godot` export produces Godot SpriteFrames.
- Added Shader Skills and Sprite Stack Animation as scoped references, not default Godot recommendations.
- Expanded the catalog to 378 resources and 122 installables.

## [0.7.1] - 2026-12-07

- Added safe first-party skills/rules copy-install: dry-run by default, only selected or profile-matched local files, existing destination files are never overwritten, and existing project `AGENTS.md` is never modified.
- Added a standalone `copy_local_resources.py` helper and an independent PowerShell `-ApplyLocalResources` switch that copies without running third-party installers or writing MCP config.
- Skills copy under `.agents/skills/<skill-id>/`; rule templates stage under `.agents/rules/DevTools/` for review and manual adoption.

## [0.7.0] - 2026-12-07

- Added the first-party, offline `ai-resources/local-mcps/devtools_mcp_server.py` MCP server with tools to list domains, search DevTools knowledge/resources, plan project setup, and read bundled skills/rules.
- Added six reusable local `SKILL.md` resources for Windows x64 desktop, Godot, Kotlin/C++ games, WoW addons, PortableApps packaging, and authorized Windows x64 security/reversing.
- Added six drop-in `AGENTS.md` rule templates for Godot, WoW addons, Rust/C++ x64, Python backend, database/DevOps, and Windows x64.
- Registered the MCP, skills, and rules in the 375-resource directory, 120 installables, and relevant stack profiles; added a PortableApps profile and generated bundle paths.
- Added MCP protocol/catalog tests and fixed VS Code MCP config planning to use the resolved local DevTools server path.

## [0.6.1] - 2026-12-07

- Fixed `ai-resources/scripts/Install-AiProjectStack.ps1` so `-WriteMcpJson` strictly honors dry-run mode (never creates folders or writes files unless `-Apply` is also passed).
- Fixed VS Code `.vscode\mcp.json` schema handling in `Install-AiProjectStack.ps1` and `setup_project.py --emit-mcp-json --client vscode`: uses top-level `"servers"` instead of `"mcpServers"`, and `Install-AiProjectStack.ps1` now preserves all existing top-level keys (such as `"inputs"` and `"$schema"`) plus existing server entries when merging.

## [0.6.0] - 2026-12-07

- Full AI-ingestion and documentation sync across the repository:
  - Generated single-file `ai-resources/ai-bundle.md` combining the Windows 11 x64 auto-setup commands, all 12 stack profiles, all 107 actionable installables, and the full 362-resource directory for one-shot AI ingestion.
  - Updated root `AGENTS.md`, `AGENT_GUIDE.md`, `README.md`, `INDEX.md`, `llms.txt`, and root `manifest.json` so any AI pointed at `SeanShaffer88/DevTools` immediately discovers `ai-resources/` auto-setup (`setup_project.py`, `Install-AiProjectStack.ps1`, `installables.json`, `profiles.json`, `ai-bundle.md`).
  - Updated `ai-resources/playbooks/start-here-for-ai.md` and `ai-resources/CONTRIBUTING.md` to reflect the expanded catalog, Windows 11 x64 target (no ARM64), and Godot + Kotlin/C++ game-dev focus.

## [0.5.2] - 2026-12-07

- Removed Unity and Unreal Engine MCP entries from `ai-resources/` so game development resources focus on Godot and Kotlin/C++.

## [0.5.1] - 2026-12-07

- Added `ai-resources/scripts/Install-AiProjectStack.ps1`: Windows 11 x64 PowerShell 7 one-shot installer that calls `setup_project.py`, previews matched MCP servers, Agent Skills, Claude Code plugins, and VS Code extensions in dry-run mode by default, and installs them + merges `.mcp.json` / `.cursor\mcp.json` / `.vscode\mcp.json` when invoked with `-Apply` / `-WriteMcpJson`.

## [0.5.0] - 2026-12-07

- Massively expanded `ai-resources/` into an actionable AI Resource & Project Auto-Setup Hub for Windows 11 x64 (364 curated resources across 16 categories, up from 179 in 12):
  - Expanded `categories/mcp-servers.md` from 23 to 116 MCP servers covering code intelligence (Context7, Serena, Repomix, DeepWiki, Tree-sitter), databases (PostgreSQL, SQLite, Supabase, Neon, Prisma, MongoDB, Redis, DuckDB, Qdrant, DBHub), cloud/DevOps (Azure, AWS, Cloudflare, Docker MCP Gateway, Kubernetes, Terraform, Vercel, Sentry, Grafana), browser/UI/design/game engines (Playwright, Chrome DevTools, shadcn/ui, Figma, Storybook, Godot, Blender, Unity, Unreal, Mobile ADB), collaboration, and Windows 11 x64 / security / reversing tools.
  - Added four new categories: `categories/agent-skills.md` (28 Agent Skills / `SKILL.md` packs & marketplaces), `categories/plugins-and-extensions.md` (32 Claude Code plugins, LSP packs, hooks, and VS Code/Cursor/Neovim extensions), `categories/rules-and-instructions.md` (14 AI rules, `AGENTS.md`, Rulesync, Ruler, Spec Kit, OpenSpec, BMAD, Task Master), and `categories/ai-dev-utilities.md` (18 MCP managers, gateways, context packers, and AI CLIs).
  - Added machine-readable `ai-resources/installables.json` (107 directly installable items with Windows 11 x64 commands, `.mcp.json` blocks, and env var names) and `ai-resources/profiles.json` (12 project-stack bundles).
  - Added zero-dependency `ai-resources/scripts/setup_project.py` to detect any project's stack read-only and emit recommended MCPs, skills, plugins, extensions, rules, and ready-to-save `.mcp.json`.
  - Added `ai-resources/playbooks/auto-setup-for-project.md`, extended `ai-resources/scripts/validate.py`, and added unit tests in `tests/test_ai_resources_setup.py`.

## [Unreleased]

- Added localization steps and test checks to help you find missing translations and text that does not fit before release.
- Added 111 GitHub references to the Godot guide so developers can find tools for making assets, building levels, and testing Android games without starting from scratch. The list includes Rune for standalone interfaces, Scrapling for permitted web research, and Construct for editable 3D props and scenes.
- Added three read-only Godot static auditors to `ai_tools` (suite now 39
  commands), each with a guide, checked-in fixtures, and offline tests:
  `translation-csv-auditor` (Godot CSV translation structure, printf/`{name}`
  placeholder drift, locale tags, duplicate keys, `.translation` registration,
  and optional `tr()` usage cross-check), `collision-layer-auditor` (2D/3D
  collision layer/mask matrix from scenes, instanced scenes, project layer
  names, and literal script assignments; flags dead masks, unscanned/unnamed
  layers, ray/shape-cast area/body opt-in mistakes, and Areas with monitoring
  off while signals are connected), and `animation-track-auditor`
  (AnimationPlayer track NodePath resolution including instances and `%Unique`
  names, Godot 3→4 property renames, method tracks, duplicate tracks, autoplay,
  and literal `play()`/`queue()` animation names). All three are original
  implementations under the repo MIT license, standard library only, no network
  or file writes; sources and the selection rationale are recorded in
  `docs/GODOT-TOOL-RESEARCH-2026-12.md`. Updated the dispatcher registry,
  `ai_tools/manifest.json`, `toolkit.json` `aiUtilities` (`fixtureCoverage` 39),
  the `ai_tools` and root READMEs, and `AGENT_GUIDE.md`; added fixtures and tests
  to `tests/test_ai_tools.py`. Verified on Python 3.11 (offline suite green);
  Godot itself was not run (no engine binary in the working sandbox).
- Added `ai_tools/manifest.json`: a machine-readable index of all 36 `ai_tools`
  dispatcher commands (command, module, guide, purpose) plus the shared report
  envelope and exit-code contract, generated from the `ai_tools/__main__.py`
  registry.
- Added `tests/test_toolkit_contract.py`: cross-platform drift guards tying
  `toolkit.json` helper paths to the root `*.ps1` files present, `VERSION` to
  `toolkit.json`, `ai_tools/manifest.json` and `toolkit.json` `aiUtilities`
  to the dispatcher registry, and the `schemas/*.example.json` files to any
  sibling schema's required fields. Its first run exposed pre-existing drift,
  since fixed in `toolkit.json`: the five root helpers
  (`Get-PolicyDiagnostics.ps1`, `Get-SandboxReport.ps1`,
  `Manage-CrashSymbolVault.ps1`, `New-SandboxJob.ps1`,
  `Register-SandboxInboxTask.ps1`) are now listed in `helpers[]` with
  parameters, write scopes and exit codes taken from each script's own help;
  the three dispatcher commands missing from `aiUtilities`
  (`toolchain-lock`, `userscript-metadata-checker`, `wow-addon-packager`) are
  now listed there too, `aiUtilities.fixtureCoverage` reads 36, and
  `requires.powerShellByHelper` records the `>=7.4` minimum of the three
  sandbox scripts. `Get-SandboxReport.ps1` and
  `Register-SandboxInboxTask.ps1` emit no schema-1 JSON result, so their
  entries carry no `resultSchemaVersion`. The contract suite is green.
- `docs/EXIT-CODES.md` now documents the Python tools convention as a third
  named convention (`0` pass, `1` invalid input/runtime/IO error, `2`
  error-severity finding or policy/drift failure; legacy Python utilities keep
  `0`/`2`/`125`, some also `3` and `124`), matching `AGENT_GUIDE.md`.
- Split the README: per-helper reference moved to `docs/HELPERS.md`, exit codes to
  `docs/EXIT-CODES.md`, and all trust/security warnings consolidated into
  `docs/THREAT-MODEL.md`. The README is now the quickstart only.
- Made every example path non-personal: one canonical `$tools` opener
  (`$env:DEVTOOLS`, falling back to the repo root) replaces the maintainer's
  hardcoded paths.
- Added a "Which file do I read first?" decision table and a "What this repo is NOT"
  section to the README.
- Added `LICENSE` (MIT) and `VERSION` (0.4.0, matching `toolkit.json`).
- Added a PowerShell/.NET version matrix (`docs/HELPERS.md`) and a "What runs what"
  runtime table (PowerShell core, two optional Python suites).
- Documented CI: GitHub Actions already runs on `windows-latest`; added
  `.github/workflows/toolkit-tests.yml`, which runs
  `tests/Test-DevTools.ps1 -WorkRoot $env:RUNNER_TEMP`.
- `tests/Test-DevTools.ps1`: the default `-WorkRoot` is now
  `$env:TEMP\DevTools-tests` instead of a maintainer-specific path. The script
  already created a unique fixture folder under it; fixtures are still retained.
- Added `tools/prune-runs.ps1`: previews, then — only with `-Force` — deletes
  `runs/*` and `work/*` entries older than `-Days` (default 30). Nothing is deleted
  without the explicit switch.
- Corrected the domain-merge history below: the merged source repos were archived
  on 2026-11-18 and deleted on 2026-11-23; the copies in this repo are the only
  copies. (Earlier README text said both "remain on GitHub untouched" and
  "archived" in different paragraphs.)
- Glossed "Ruflo" where the validation notes used it as evidence (see the
  2026-11 validation note in `docs/HELPERS.md`): Ruflo is the maintainer's local
  read-only probe/review tooling; the claim is that fresh read-only probes and
  independent quality reviews passed, not that any external service certified this repo.

## [0.4.0] — Quality Helpers

- Windows UI: `Test-WindowsUi.ps1` (owned process, explicit `-AllowActions` for
  actions) and `Compare-UiSnapshot.ps1` (matching DPI/theme/locale contexts). Live
  WPF was tested; these checks do not certify accessibility. The UIA sidecar uses
  installed Windows PowerShell 5.1; public helpers require PowerShell 7.
- Memory/data: `Invoke-NativeMemoryTest.ps1`, `Test-DataMigration.ps1`,
  `Invoke-ParserFuzz.ps1`.
- Managed/privacy: `Compare-ManagedApi.ps1`, `Find-PrivateData.ps1`.
- Performance: `Invoke-WindowsPerformance.ps1`.
- Games: `Test-GameAssets.ps1`, `Invoke-GameplayReplay.ps1`.
- Android lifecycle: `Invoke-AndroidLifecycle.ps1`.
- WoW diagnostics: `New-WowDiagnosticsAddon.ps1`.
- Quality resources under `resources/quality/v1`, searched via
  `Get-DevReference.ps1 -Resources`; `resources/Test-MediaAttribution.ps1`.
- Repeatable suites: `tests/Test-QualityFoundations.ps1`,
  `tests/Test-QualityNative.ps1`, `tests/Test-QualityGames.ps1`.

## 2026-11-23 — Resource audit additions

- A full audit of every owned repo on 2026-11-23 added the final two resource
  collections: `av-scrub-index/` and `prompt-architect/`. Their source repos were
  archived on GitHub on 2026-11-23 and deleted afterwards; this repo is the live home.

## 2026-11-18 — Knowledge-library merges

- Merged into this repo as self-contained domains, each with its own
  `manifest.json`, `AGENTS.md` and `ai-bundle.md`: PortableApps.com packaging
  (`portableapps/`, from PafDev), WoW addon development (`wow-addons/`, from
  WowDev), Kotlin Android (`kotlin/`, from KotlinDev), Godot for Android
  (`godot/`, from GodotDevTools, including its nine editor addons as an openable
  project in `godot/toolbox/`), the ai-knowledge-vault resource index
  (`ai-resources/`), ForAI (`forai/`) and WinDevKit (`windevkit/`).
- The seven source repos were archived on GitHub on 2026-11-18, and deleted on
  2026-11-23. The copies in this repo are now the only copies.
