# Changelog

All notable changes to this repo. The current version is in [`VERSION`](VERSION) and
in `toolkit.json` (`version`); both read **0.4.0**.

## [Unreleased]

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
