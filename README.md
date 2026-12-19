# Local Developer Toolkit

A local, offline-first developer toolkit: a root layer of PowerShell 7 helpers for
inspecting, building and checking Windows / WoW / Android projects, optional
Python tool suites, and a twelve-domain development knowledge library. No install,
no telemetry, no automatic downloads.

**On this page:** [Start here](#start-here) · [Guide](#help-and-reference) · [Changelog](CHANGELOG.md)

## Start here

> **For AI agents:** start with [`llms.txt`](llms.txt) for the compact
> machine-readable map, or [`INDEX.md`](INDEX.md) for the full router.

At project kickoff or when you resume work, use [the helper guide](docs/HELPERS.md)
to find a check for the next task. For standalone validation tools and synthetic
examples, use the [aitools catalog](https://github.com/SeanShaffer88/aitools/blob/main/docs/AI-INDEX.md).
For native Windows smoke tests without taking desktop focus, use the
[aitools off-screen Win32 harness](https://github.com/SeanShaffer88/aitools/blob/6ceeb07420811d780cd1961bde634e673e547671/docs/WINDOWS-DEV.md#native-win32-smoke-tests-on-an-off-screen-desktop).
Use synthetic inputs and isolate the test app's state separately.

Keep a link to the appropriate helper in the project instructions. In the
handoff, record what ran, what it proved, and which checks remain open. A
substitute check must prove the same behavior before it can close a requirement.

## Help and reference

<details>
<summary>Usage and troubleshooting</summary>

## Which file do I read first?

| If you want… | Read |
| --- | --- |
| The compact machine-readable map of the whole repo | [`llms.txt`](llms.txt) |
| To route a task to the one best file or domain | [`INDEX.md`](INDEX.md) |
| To auto-equip an AI with MCP servers, skills, plugins, and rules for a project | [`ai-resources/playbooks/auto-setup-for-project.md`](ai-resources/playbooks/auto-setup-for-project.md) (or single-file [`ai-resources/ai-bundle.md`](ai-resources/ai-bundle.md)) |
| The machine-readable index of the root toolkit (helpers, parameters, evidence) | [`toolkit.json`](toolkit.json) |
| Cross-domain routing for the Python tools | [`AGENT_GUIDE.md`](AGENT_GUIDE.md) |
| The full per-helper reference manual | [`docs/HELPERS.md`](docs/HELPERS.md) |
| What any exit code means | [`docs/EXIT-CODES.md`](docs/EXIT-CODES.md) |
| The trust boundaries and safety rules, in one place | [`docs/THREAT-MODEL.md`](docs/THREAT-MODEL.md) |
| The Python tool suite's commands, schemas and limits | [`ai_tools/README.md`](ai_tools/README.md) |
| The shared PowerShell module's functions and security notes | [`lib/DevToolsCommon.md`](lib/DevToolsCommon.md) |
| A domain's file map and reading order | That domain's `manifest.json`, then its `AGENTS.md`; `ai-bundle.md` is the whole domain in one file |
| Versioned resources and recipes | [`resources/index.json`](resources/index.json), or search with `Get-DevReference.ps1 -Resources` |
| Developer notes from real projects: fixes, traps, and checks to repeat | [`development/project-notes/README.md`](development/project-notes/README.md) |
| To translate an app, game, document, or subtitle file | [Offline translation and localization guide](development/translation/README.md) |
| What changed, and when | [`CHANGELOG.md`](CHANGELOG.md) |

## What this repo is NOT

- Not an installer or a package: nothing here installs, and no helper installs
  packages or applications for you.
- Not signed, and no helper signs artifacts.
- Not a release tool: no helper creates releases or tags.
- Not a credential store: no helper supplies, stores or asks for credentials.
- Not a feature enabler: no helper changes global settings or enables features.
- Not a sandbox: helpers run with your rights. See [`docs/THREAT-MODEL.md`](docs/THREAT-MODEL.md).
- Not a cloud service. Tools run locally. A dependency audit or GitHub evidence
  check uses the network only when you request it.

## What runs what

| Layer | Runtime | Where |
| --- | --- | --- |
| Core helpers | PowerShell 7 + built-in .NET — nothing else | Repo root `*.ps1`, `lib/` |
| AI-native utilities (39 tools) | Python 3.10+, standard library only | `ai_tools/` |
| GateRunner | Python 3.11+, standard library only | `workflow_tools/gaterunner/` |
| FieldVerify | Python 3.10+, standard library only | `workflow_tools/fieldverify/` |
| Project Desk | Python 3.11+, standard library only | [`workflow_tools/project_desk/`](workflow_tools/project_desk/README.md) |
| Bundled Lua 5.1.5 | Prebuilt local `lua.exe` / `luac.exe` (explicitly approved; upstream MIT license retained in `tools/lua-5.1.5/`) | `tools/lua-5.1.5/` |

PowerShell version exceptions (7.1 / 7.3 minimums, and the two Windows PowerShell 5.1
sidecars) are one matrix in [`docs/HELPERS.md`](docs/HELPERS.md#powershell-and-net-version-matrix)
and in machine-readable form in `toolkit.json` (`requires.powerShellByHelper`).
Windows PowerShell 5.1 is not supported for host helpers.

## 60-second usage

Run these examples inside PowerShell 7:

```powershell
# One canonical opener for every example in these docs.
# Set $env:DEVTOOLS once, or run from a clone of this repo.
$tools = if ($env:DEVTOOLS) { $env:DEVTOOLS } else { (Resolve-Path .).Path }
# Maintainer's own machine, for reference only: $env:DEVTOOLS = 'C:\Users\<you>\Repo\DevTools'
# Scripts that live inside this repo should instead use $PSScriptRoot
# (or Split-Path $PSScriptRoot -Parent when they sit in a subfolder such as tests/).
```

```powershell
& "$tools\Get-DevEnvironment.ps1" -Json
& "$tools\Get-ProjectInfo.ps1" -ProjectPath 'C:\Projects\My App' -Json
Get-Help "$tools\Invoke-DevBuild.ps1" -Full
```

Why `pwsh -NoProfile -File` everywhere: a PowerShell profile can define aliases and
functions that shadow the helpers, so examples and the build runner always start
from a clean profile. For PowerShell scripts, select `pwsh.exe` explicitly and pass
`-NoProfile`, `-File`, and the script path as separate arguments; the runner never
constructs shell command strings.

```powershell
# Run from a caller .ps1 launched with: pwsh -NoProfile -File .\build-local.ps1
& "$tools\Invoke-DevBuild.ps1" `
  -ProjectPath 'C:\Projects\My App' -Executable 'cmake.exe' `
  -ArgumentList @('--build', 'build', '--config', 'Debug') `
  -ArtifactPath @('build\Debug\My App.exe')
exit $LASTEXITCODE
```

Exit codes come in two named conventions — **legacy helpers** and
**runtime-wave helpers** — tabulated in [`docs/EXIT-CODES.md`](docs/EXIT-CODES.md).
Short version: `0` pass, `2` definite failure, `3` unknown evidence (runtime-wave
only), `125` setup failure.

Global agent instructions on the maintainer's machine
(`%USERPROFILE%/.codex/AGENTS.md` — the maintainer's own path, shown as a pattern)
tell new local chats to discover this toolkit and use the appropriate helpers during
authorized project work. Other machines, profiles and chat products need their own
equivalent guidance and access to this folder.

## Trust and safety, in one place

All of it — "this runner is not a sandbox", child output may contain sensitive
information, dumps cannot be sanitized by text redaction, which operations need an
explicit acknowledgement switch, and how the shared module's secret redaction works —
is consolidated in [`docs/THREAT-MODEL.md`](docs/THREAT-MODEL.md). Read it before
running anything that executes code or touches a device. Vulnerability reporting:
[`SECURITY.md`](SECURITY.md).

## CI and validation

This repo is **not** local-only. GitHub Actions runs on push and pull request
(`windows-latest`): `.github/workflows/checks.yml` parses every PowerShell script
and runs the Python suites, and `.github/workflows/toolkit-tests.yml` runs the
PowerShell toolkit suite the same way you would locally:

```powershell
pwsh -NoProfile -File "$tools\tests\Test-DevTools.ps1" -WorkRoot $env:TEMP\DevTools-tests
```

`-WorkRoot` is the local scratch folder the suite creates its unique fixture folder
under; the default is `$env:TEMP\DevTools-tests`. Fixtures and run evidence are
retained — the suite performs no recursive deletion, by design.

Repeatable suites: `tests/Test-DevTools.ps1`, `tests/Test-BinaryAddon.ps1`,
`tests/Test-PackageReferences.ps1`, `tests/Test-Extensions.ps1`,
`tests/Test-RuntimeSdkDependencies.ps1`, `tests/Test-WindowsDiagnostics.ps1`,
`tests/Test-PlatformResources.ps1`, plus the quality suites in
[`docs/HELPERS.md`](docs/HELPERS.md). Evidence files are indexed in `toolkit.json`.

### Cleaning up retained evidence

Retained `runs/` and `work/` evidence grows over time. Prune it deliberately:

```powershell
pwsh -NoProfile -File "$tools\tools\prune-runs.ps1" -Days 30          # preview only
pwsh -NoProfile -File "$tools\tools\prune-runs.ps1" -Days 30 -Force   # delete what the preview listed
```

Nothing is deleted without `-Force`, and only entries older than `-Days` are touched.

## The knowledge library and the Python suites

**Start with [`INDEX.md`](INDEX.md)** — the master map with a task routing table —
or the machine-readable [`manifest.json`](manifest.json).

| Domain | Folder | Start |
| --- | --- | --- |
| Windows desktop development system | [`knowledge/`](knowledge/) | `knowledge/manifest.json` |
| Flutter development pack (14 guides; Flutter 3.50.0 / Dart 3.14.0 snapshot, November 2026) | [`flutter/`](flutter/) | `flutter/manifest.json` |
| PortableApps.com packaging | [`portableapps/`](portableapps/) | `portableapps/manifest.json` |
| World of Warcraft addon development | [`wow-addons/`](wow-addons/) | `wow-addons/manifest.json` |
| Kotlin Android apps and games | [`kotlin/`](kotlin/) | `kotlin/manifest.json` |
| Godot for Android games and apps | [`godot/`](godot/) | `godot/manifest.json` |
| AI resources & project auto-setup hub (378 resources, 122 installables, 13 profiles, first-party offline MCP/skills/rules) | [`ai-resources/`](ai-resources/) | `ai-resources/manifest.json` |
| AV/EDR scrub-tool index | [`av-scrub-index/`](av-scrub-index/) | `av-scrub-index/dist/index.json` |
| Prompt-engineering library | [`prompt-architect/`](prompt-architect/) | `prompt-architect/README.md` |
| ForAI resource library | [`forai/`](forai/) | `forai/AI_INDEX.md` |
| WinDevKit shared development resources | [`windevkit/`](windevkit/) | `windevkit/docs/CATALOG.md` |
| AI-native Python utilities (39 tools) | [`ai_tools/`](ai_tools/) | `ai_tools/README.md` |
| Workflow tools (GateRunner, FieldVerify) | [`workflow_tools/`](workflow_tools/) | `workflow_tools/README.md` |

The PortableApps, WoW, Kotlin and Godot domains were merged in from their former
repos on 2026-11-18, with ForAI, WinDevKit and the AI resource index the same day,
and the final two collections on 2026-11-23. The source repos were archived on
2026-11-18 and deleted on 2026-11-23; the copies here are the only copies. Full
history: [`CHANGELOG.md`](CHANGELOG.md).

## License and version

This repo is under the MIT License — see [`LICENSE`](LICENSE). Bundled Lua 5.1.5
keeps its own upstream MIT license and COPYRIGHT notice under `tools/lua-5.1.5/`.
Current version: **0.7.3**, recorded in [`VERSION`](VERSION) and in `toolkit.json`.

</details>
