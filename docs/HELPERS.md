# Helper reference

The full per-helper reference for the root PowerShell toolkit. The [README](../README.md)
is the quickstart; this page is the manual. Every example assumes the canonical opener:

```powershell
# One canonical opener for every example in these docs.
# Set $env:DEVTOOLS once, or run from a clone of this repo.
$tools = if ($env:DEVTOOLS) { $env:DEVTOOLS } else { (Resolve-Path .).Path }
# Maintainer's own machine, for reference only: $env:DEVTOOLS = 'C:\Users\<you>\Repo\DevTools'
# Scripts that live inside this repo should instead use $PSScriptRoot
# (or Split-Path $PSScriptRoot -Parent when they sit in a subfolder such as tests/).
```

For a disposable Windows VM or Android emulator, use the [aitools Test Bench Preflight](https://github.com/SeanShaffer88/aitools/blob/main/docs/TEST-BENCH-PREFLIGHT.md) before a long run. It checks local headroom and recent target observations. It does not acquire a lock, check the desktop itself, or replace native tests.

Use the [aitools local development starters](https://github.com/SeanShaffer88/aitools/blob/main/templates/local-dev-starters/README.md)
to prepare browser tests, Godot unit tests, a mock API, and Blender asset checks before a project needs them.
The starters use sample data. They do not replace the required tests for an app or game.

Use the [aitools Local Toolbox CLI](https://github.com/SeanShaffer88/aitools/blob/main/docs/LOCAL-TOOLBOX.md) to find installed tool paths, check resource headroom, and preview a GateRunner gate. Review the gate and its checkout before you run it. The inventory does not test the tools or replace a release check.

Use [aitools Local Helper Handoff](https://github.com/SeanShaffer88/aitools/blob/main/docs/LOCAL-HELPER-HANDOFF.md) to route a reviewed offline evidence request to one approved checker. It plans by default. It cannot start agents, a VM, or a release.

Use the [aitools folder-export CLI contract tests](https://github.com/SeanShaffer88/aitools/blob/main/docs/FOLDER-EXPORT-CLI-TESTS.md) to check a trusted exporter with synthetic files. They do not verify the GUI or certify that a real report is safe to share.

Use the [aitools Change-to-Check Planner](https://github.com/SeanShaffer88/aitools/blob/main/docs/CHANGE-TO-CHECK.md) to suggest checks from a Git diff and a reviewed recipe. It reports unmatched paths and retains checks marked always required. It does not run checks or waive project requirements.

Use the [aitools BLAKE3 memory harness](https://github.com/SeanShaffer88/aitools/blob/main/harnesses/profiling/blake3-memory/README.md) to compare single-thread and two-thread hashing on the same synthetic bytes. This verifies digest parity and measures hashing only, not transfer speed.

Use the [aitools Windows copy benchmark](https://github.com/SeanShaffer88/aitools/blob/main/docs/WINDOWS-COPY-BENCH.md) to compare synthetic copy runs against Robocopy and verify the output. Time the verification separately. This test does not measure cold-cache or network performance.

Use the [aitools Windows sequential copy pilot](https://github.com/SeanShaffer88/aitools/blob/main/docs/WINDOWS-SEQUENTIAL-COPY.md) to measure synthetic buffered and unbuffered copies with the same flush and hash checks. The pilot also checks cancellation and refusal to overwrite. It does not measure real app or cold-cache performance.

Use the [aitools transfer recovery fixture](https://github.com/SeanShaffer88/aitools/blob/main/harnesses/testing/transfer-recovery/README.md) to check file hashes after resolving two conflicts in separate retries. The fixture does not run a copier or verify its status labels.

Use the [aitools Move safety fixture](https://github.com/SeanShaffer88/aitools/blob/main/harnesses/testing/transfer-recovery/README.md#move-safety-fixture) to check two-target copies and source retention. It does not run a copier or prove durability.

Use the [aitools NTFS cross-volume fixture](https://github.com/SeanShaffer88/aitools/blob/5e4f17eb0861266744cd2a93860fac96abcccae2/docs/NTFS-CROSS-VOLUME-FIXTURE.md) to compare synthetic file bytes, a benign named stream, UTC write time, and identity across two fixed NTFS volumes. It does not run a move or delete any files.

| Helper | Purpose | Writes |
| --- | --- | --- |
| `Get-DevEnvironment.ps1` | Inventory command paths, safe version probes, Visual Studio installations, and Android SDK directories | None |
| `Get-ProjectInfo.ps1` | Inspect bounded project markers, instruction filenames, wrappers, and Git branch | None |
| `Invoke-DevBuild.ps1` | Run an explicit executable once; record output, exit codes, and requested artifact hashes | `runs/<unique-run>/` plus whatever the explicit command writes |
| `Get-DllInfo.ps1` | Read PE architecture, imports/exports and export changes without loading targets | None |
| `Test-WowAddon.ps1` | Check TOC metadata, interface selection and safe Lua/XML load references | None |
| `Get-AndroidDiagnostics.ps1` | Offline APK metadata or finite diagnostics for an explicit device serial | No helper files; device mode may start local ADB server |
| `Test-Package.ps1` | Inventory, hashes, manifest and explicitly expected PE architecture | None |
| `New-DevProject.ps1` | Generate one of five local source templates without executing tools | Explicit new destination only |
| `Get-DevReference.ps1` | Search six original local operational notes and source pointers | None |
| `Test-RuntimeRequirements.ps1` | Compare declared architecture/version runtime needs against host or explicitly supplied evidence | None |
| `Test-SdkCompleteness.ps1` | Structural Windows native/.NET/Android/Java SDK components, distinct from environment configuration | None |
| `Resolve-NativeDependencies.ps1` | Bounded static import/export/forwarder candidate graph; unsupported loader contexts remain unknown | None |
| `Get-DependencyAudit.ps1` | Supported offline lock graphs, supplied license/advisory evidence and optional explicit online .NET audit | Explicit output only; explicit online mode queries configured sources without restore |
| `Export-CrashDiagnostics.ps1` | Bundle one explicit owned process's diagnostics, optional selected logs/minidump | New destination only |
| `Test-DllContract.ps1` | Static contract checks; explicit trusted-owned primitive calls in a separate child | Unique child-result evidence; executes selected DLL only with acknowledgement |
| `New-InstallerTestLab.ps1` | Generate a reviewable Windows Sandbox install/upgrade/uninstall lab and guest assertions | New lab/results mapping; does not launch VM or installers on host |
| `New-BuildSandbox.ps1` | WSL2 (Windows Home compatible) disposable build/test sandbox: `-BuildImage` bakes a hardened C++/Python/C# golden image; `-JobFolder`/`-InboxRoot` run validated job folders offline as an unprivileged user with DevTools mounted read-only, then unregister the distro. Job format: `templates/build-sandbox-job/JOB-FORMAT.md` | New image/results/outbox directories; per-run distro under `%LOCALAPPDATA%\BuildSandbox\instances` removed after each run; `-BuildImage` uses apt network inside the temporary distro only |
| `Manage-WowClientProfile.ps1` | Create/import/verify client/Interface/Lua profiles with hashed sources and SavedVariables as data | Explicit new profile destination only |
| `Test-WowLua.ps1` | Real matching-interpreter syntax checks and optional trusted Lua event/API mock harness | Child process only; no source writes or dependency installation |
| `Test-AndroidArtifact.ps1` | Installed aapt2 manifest/permission decoding, zipalign and apksigner verification | None; never signs/installs |
| `Invoke-AndroidTest.ps1` | Explicit selected-device state/launch/startup/screenshot/memory/frame-stat snapshots | New results directory; only requested Launch/Startup changes app state |
| `Compare-DevBuild.ps1` | Capture/compare explicit toolchain/configuration/input/artifact evidence and hashes | Explicit new capture output; never rebuilds |
| `toolkit.json` | Machine-readable entrypoint and interface index | None |

## DLL And WoW Checks

```powershell
& "$tools\Get-DllInfo.ps1" -Path 'C:\Build\Example.dll' -Json
& "$tools\Get-DllInfo.ps1" -Path 'C:\Build\New.dll' -CompareTo 'C:\Build\Old.dll' -Json
& "$tools\Test-WowAddon.ps1" -AddonPath 'C:\Addons\Example' -InterfaceVersion 30300 -Json
```

DLL inspection reads bounded PE structures without loading the file: named/ordinal exports, forwarders, imports and machine architecture. Comparison identifies added/removed export identities and architecture changes; it does not certify complete ABI compatibility. Delay imports, managed API surface, dependency resolution and signature trust are not checked.

The addon validator requires `-TocPath` when several TOCs exist. It checks TOC metadata, numeric interfaces, missing/duplicate load entries, XML includes/scripts, cycles and contained paths. DTDs/external entities and reparse-point escapes are refused. Lua syntax, WoW API behavior, installed dependencies and in-game behavior remain `NotPerformed`.

## Android And Package Checks

```powershell
& "$tools\Get-AndroidDiagnostics.ps1" -ApkPath 'C:\Build\Example.apk' -Json
# Explicit device operation; may start the local ADB server:
& "$tools\Get-AndroidDiagnostics.ps1" -DeviceSerial 'YOUR_SERIAL' -PackageName 'local.example.app' -LogLines 200 -Json
& "$tools\Test-Package.ps1" -PackagePath 'C:\Build\Package' -ManifestPath 'C:\Build\package-manifest.json' -ExpectedArchitecture x64 -Strict -Json
```

Offline APK inspection reads ZIP metadata and SHA256 without extraction or ADB. Names remain case-sensitive. Binary manifests are identified, not decoded; signatures, installability and runtime behavior are not certified. Device mode requires a serial, finite commands and timeouts. It performs no install, uninstall, activity launch or log clearing. Package-filtered logcat uses one finite call per PID (at most eight), with at most `LogLines` per PID. Stdout/stderr are capped at 2 MiB each and may contain sensitive device logs. No real device was used for toolkit validation; fake ADB tests check arguments, multiple PIDs, output bounds, errors and timeouts.

Package manifest example (omit `sha256` if no expected hash):

```json
{"schemaVersion":1,"files":[{"path":"Example.dll","required":true},{"path":"data/example.json","required":false}]}
```

Optional `sha256` must be exactly 64 hexadecimal characters; required defaults to true. Paths must stay inside the package; duplicates, traversal, alternate streams and reparse points are refused. Unexpected files fail only with `-Strict`, which requires a manifest. The manifest itself is excluded from unexpected payload files. Static checks do not test installer upgrades, running-instance closure, shortcuts/startup settings, runtime dependencies or preserved data/settings.

`Test-Package.ps1 -MaxHashBytes` optionally caps the cumulative bytes hashed. A file that cannot fit the remaining budget is reported with `HashBudgetExceeded` and a null hash. The helper skips PE inspection for that file and returns exit `2` with incomplete hash coverage. A budget of zero still hashes empty files.

## Project Templates And Offline References

```powershell
& "$tools\New-DevProject.ps1" -Template NativeDll -Destination 'C:\Projects\NewLibrary' -Name NewLibrary -Json
& "$tools\New-DevProject.ps1" -Template WowAddon -Destination 'C:\Projects\NewAddon' -Name NewAddon -InterfaceVersion 30300 -Json
& "$tools\New-DevProject.ps1" -Template AndroidGame -Destination 'C:\Projects\NewGame' -Name NewGame -Json
& "$tools\Get-DevReference.ps1" -Query 'manifest' -Category Packaging -Json
```

Templates: `WindowsConsole`, `NativeDll`, `WowAddon`, `AndroidApp`, `AndroidGame`. Existing destinations are refused; names are safe identifiers. WindowsConsole defaults to verified local `net10.0`; a matching SDK/reference pack is required. Its NuGet configuration clears package sources. NativeDll has a C ABI sample and CMake build. On MSVC its sample-local default is an arithmetic-only CRT-free DLL; the generated README explains the narrow flags and when to reassess them. The addon template uses author Malikor and requires an explicit interface number.

Android templates use native Java platform APIs, include SVG mockups, and have a local `Build.ps1`. Explicitly running that build compiles Java, runs the installed D8 JAR, links an APK with aapt2, adds DEX and checks alignment. Verified local combination: JDK 21, SDK `android-36`, Build Tools `36.0.0`. Unique build folders retain logs and actual exit codes. Both Android template artifacts were built locally as **unsigned APKs**. No keys, signing, installation or device/runtime validation occurred. Generation itself runs no toolchain commands.

References are locally authored operational notes with provenance/version scope, not a complete offline SDK mirror. Search reads local files only; upstream URLs are pointers and are never fetched by the helper. Future chats should read this README and `toolkit.json` first.

Offline APK inspection checks up to 50,000 central-directory entries and 32 MiB of central-directory metadata before opening ZIP entries.

## Runtime, Dependency And Execution Tools

Use `Get-Help <selected-helper-path> -Detailed` before first use. New runtime-wave tools use exit **0** for applicable passes, **2** for a definite mismatch/failure (or observed differences for build comparison), **3** for unavailable/unknown required evidence, and **125** for malformed/setup failure. Legacy helper exit conventions above are retained. A passing fixture test of expected Unknown is not host/runtime certification.

Runtime requirement examples live in `schemas/runtime-requirements.example.json` and `schemas/runtime-inventory.example.json`. Supplied inventories are labelled supplied evidence; absent records imply missing only with complete coverage. Numeric versions, prereleases, framework names and architecture are explicit. SDK checks establish structural presence, not compile/link success. Fresh host discovery found Windows SDK 10.0.26100.0 CRT/UM headers and libraries present; missing developer INCLUDE/LIB configuration can still cause compilation failure. The dependency resolver never loads inspected binaries or pretends to emulate the full Windows loader: unsupported API-set/SxS/delay/dynamic contexts remain unknown.

Dependency audit emits `DevTools.ComponentInventory/1`, not certified SPDX/CycloneDX. Offline license/advisory absence is Unknown; online .NET audit is an explicit opt-in and uses `--no-restore`. Recorded cache/license claims do not establish security or legal redistribution rights. See helper schemas/examples and resource recipes.

Crash bundles require an owned PID, and optional start-time matching protects target identity. Binary dumps may include private application memory; text redaction cannot promise to sanitize dumps. DLL contract calls require `-ExecuteTrusted` and a declared primitive signature contract. DLL initialization code executes in the selected child; a subprocess is not a security sandbox. The ordinary PE inspector never loads its target. Installer-lab generation does not certify install/upgrade/uninstall: review and explicitly run the generated lab in a supported disposable Windows Sandbox. No host installer execution or feature enabling occurs.

## Approved Local Lua And Platform Tests

The user explicitly approved official **Lua 5.1.5** source and a local build. Interpreter/compiler: `tools/lua-5.1.5/bin/lua.exe` and `luac.exe`; exact upstream MIT/COPYRIGHT retained. Source archive SHA256 is `2640fc56a795f29d28ef15e13c34a47e223960b0240e8cb0a82d9b0738695333`, matching lua.org's published checksum. `tools/lua-5.1.5/provenance.json` records source URL, compiler/SDK, actual corrected build exit and artifact hashes. The approved archive includes its original offline Lua 5.1 manual under `tools/lua-5.1.5/verified-build/source/lua-5.1.5/doc/manual.html`.

Rebuild only when needed using `tools/lua-5.1.5/Build-Lua.ps1 -Destination <new-directory>`; it verifies the existing pinned archive, validates tar paths/types, uses installed MSVC/SDK, and never downloads or changes PATH. The initial build failed because vcvars omitted UCRT paths; the recorded successful build supplies verified SDK include/library flags. Sources remain unchanged. A newer Lua language version is not substituted for a legacy client's selected profile.

`Manage-WowClientProfile.ps1` imports explicit client/API/SavedVariables data without executing it. The included ExampleWrath profile and event harness are illustrative, not authentic game API snapshots. `Test-WowLua.ps1` uses compile-only `loadfile` syntax checks and an explicitly selected trusted harness. Use `-TocPath` for multiple TOCs and the actual client's Interface. Real Lua good/bad syntax, no-execution marker and mock event/timeout tests ran; real game, taint and secure execution remain unperformed.

`Test-AndroidArtifact.ps1` separately reports binary manifest/permission decoding, ZIP alignment and signature verification. The actual unsigned template APK passes manifest/alignment and correctly fails signature. ZIP 16 KiB alignment is not full ELF load-segment compatibility or release-policy certification. `Invoke-AndroidTest.ps1` requires explicit serial/package/tasks. Startup requires semantic `Status: ok`; printed errors/timeouts and absent evidence are nonpass even with process exit 0. Memory and FrameStats retain raw data without resetting counters. Fake-ADB fixtures prove argv, binary capture and failure orchestration only; no real device execution is claimed.

## Shared Helper Module

New helpers should `Import-Module lib/DevToolsCommon.psm1` instead of copying path, JSON, process or result boilerplate. It provides:

- local path and contained-path resolution that refuses UNC/device paths, ADS, reserved names and reparse points
- bounded tree, byte, strict UTF-8 and JSON readers
- atomic writes
- canonical JSON
- streamed SHA-256
- shell-free process execution with timeouts, output caps, closed stdin and Job Object cleanup of descendants
- result envelopes with secret redaction

See `lib/DevToolsCommon.md` for per-function inputs, security notes, residual risks and an audit of the older duplicated helpers, which remain unchanged. Validate with `tests/Test-DevToolsCommon.ps1`.

## Versioned Resources

Search `Get-DevReference.ps1 -Resources -Query <text> -Json` for original versioned documentation and recipes. Omit `-Resources` to retain the original six-note library. `resources/index.json` also records approved Lua tool/source provenance. Resource categories include runtime/SDK/dependencies/crash/contracts/installer/WoW/Android/build/fixtures/cache/recipes.

- `resources/fixtures/v1/fixtures.json`: original inert good/broken PE/APK/addon/config fixtures, hashes and expected results. Recreate into a new folder with `resources/New-RegressionFixture.ps1`. Header-only DLLs are reader fixtures and must not be loaded; metadata-only APKs are not installable.
- `resources/cache/catalog.json`: offline original fixture and specifically approved Lua archive records with hashes/source/license/provenance. Verify using `resources/Test-CacheCatalog.ps1 -CatalogPath <catalog> -Json`; missing/corrupt entries fail and unknown provenance/license is Unknown. No automatic cache fetching exists.
- `resources/docs/v1` and `resources/recipes/v1`: original source-linked notes and bounded procedures with tested versus unperformed gates. No complete Windows/Android SDK documentation mirror is claimed.

## Validation And Extension

Run `pwsh -NoProfile -File '$tools\tests\Test-DevTools.ps1'`. The test script creates a unique fixture under the current chat workspace's `work` folder by default; override `-WorkRoot` for another local scratch directory. Fixtures and run evidence are retained; the suite performs no recursive deletion.

Repeatable suites: `tests/Test-DevTools.ps1`, `tests/Test-BinaryAddon.ps1`, `tests/Test-PackageReferences.ps1`, `tests/Test-Extensions.ps1`, `tests/Test-RuntimeSdkDependencies.ps1`, `tests/Test-WindowsDiagnostics.ps1`, `tests/Test-PlatformResources.ps1`. Evidence files are indexed in `toolkit.json`. They retain actual commands, exit codes, checks, limits and fixture paths. No recursive cleanup occurs. Tests explicitly build/run trusted fixture code only; inspection helpers never load arbitrary inspected DLLs or execute addon files.

The catalog-indexed validation suites accept `-EvidenceDirectory` for an existing local folder. Each suite keeps its usual evidence filename. Use `-Verbose` to display the resolved evidence path. Without this option the evidence goes to the toolkit root. `-WorkRoot` controls fixture placement in the suites that support it.

`validation-summary.json` is a snapshot of those suite outcomes plus built fixture paths, sizes and hashes. Regenerate the summary when collecting a new combined snapshot.

Earlier policy-blocked routing evidence is retained. The launcher now forwards the configured Windows sandbox backend while preserving requested worker access policy. Fresh read-only Ruflo probes and independent quality reviews succeeded. (Ruflo is the maintainer's local read-only probe and review tooling — the claim is that those probes and reviews passed, not that any external service certified this repo.) The platform/game implementation worker timed out after an actual 108-check passing run; targeted local corrections and the fresh 120-check suite are recorded separately. Long terminal operations use a trusted hidden background launcher with owned-process deadlines; launcher exit alone does not establish completion. No authentication or global access policy was weakened.

Add future helpers to `toolkit.json` with parameters, write scope, requirements and schema version. Use existing native tools; obtain confirmation before adding third-party dependencies. Keep unrelated projects unchanged.

## Quality Helpers

- Windows UI: `Test-WindowsUi.ps1` requires an owned process and explicit `-AllowActions` for actions. `Compare-UiSnapshot.ps1` requires matching DPI/theme/locale contexts. Live WPF was tested; global Tab is Unsupported and the legacy WinForms bridge remains unqualified. These checks do not certify accessibility.
- Memory/data: `Invoke-NativeMemoryTest.ps1` runs explicit trusted build manifests using verified installed ASan. `Test-DataMigration.ps1` copies fixtures before trusted migrations. `Invoke-ParserFuzz.ps1` executes acknowledged trusted targets under bounded runs; child processes are not security sandboxes.
- Managed/privacy: `Compare-ManagedApi.ps1` requires `-TrustMetadata` before bounded metadata decoding and never loads inspected assemblies; arbitrary untrusted DLL parsing is outside its contract. `Find-PrivateData.ps1` reports redacted candidates only within the selected bounded path; do not expand into home/authentication directories.
- Performance: `Invoke-WindowsPerformance.ps1` uses an owned unique WPR instance or supplied metrics. Never stop another recording, elevate automatically, or treat absent ETL analysis as measured performance.
- Games: `Test-GameAssets.ps1` checks bounded structural media/path budgets. `Invoke-GameplayReplay.ps1` requires an explicit trusted adapter and scenario; evidence is specific to that adapter. The [aitools Godot interruption fixture](https://github.com/SeanShaffer88/aitools/blob/main/docs/ANDROID-INTERRUPTION-REPLAY.md) checks synthetic touch ownership, application pause and save/reopen. It does not verify Android lifecycle behavior.
- Android lifecycle: `Invoke-AndroidLifecycle.ps1` requires explicit serial/package/tasks. Adapters require explicit trust; rotation requires an app adapter. Never change global device settings. Fake-ADB tests do not establish real-device behavior.
- WoW diagnostics: `New-WowDiagnosticsAddon.ps1` generates into a new destination using an explicit client profile. Generation does not install/run the addon; real-client taint and performance require separate checks.
- Quality resources: `Get-DevReference.ps1 -Resources` searches original UI baselines, device/asset budgets, API/save/IPC schemas and media attribution notes in `resources/quality/v1`. `resources/Test-MediaAttribution.ps1` checks supplied hashes and declared attribution; license strings do not prove legal rights.

Repeatable suites: tests/Test-QualityFoundations.ps1, tests/Test-QualityNative.ps1, tests/Test-QualityGames.ps1. Actual evidence is indexed in toolkit.json. The UIA sidecar uses installed Windows PowerShell 5.1; public helpers require PowerShell 7. UI mockups and PNG baselines are original synthetic fixtures. Real-device, in-game, elevated WPR and installer lifecycle checks remain separate gates. Read helper help before first use.

## Workflow Tools

Two standalone Python CLIs for local project workflows live in [`workflow_tools/`](../workflow_tools/README.md): [GateRunner](../workflow_tools/gaterunner/README.md) runs a reviewed `gate.toml`; [FieldVerify](../workflow_tools/fieldverify/README.md) runs a reviewed machine-checklist and writes a local evidence bundle. GateRunner requires Python 3.11+; FieldVerify requires Python 3.10+. Both use the standard library at runtime. These commands execute user-configured checks—review their configuration first. FieldVerify reports stay local; review logs before sharing.

From the repository root on Windows 11 x64:

```powershell
py -3.11 .\workflow_tools\gaterunner\gaterunner.py run .\workflow_tools\gaterunner\gate.toml --dry-run
py -3 .\workflow_tools\fieldverify\fieldverify.py init --out "$env:TEMP\fieldverify.json"
```

## AI-native Developer Utilities

The Python 3.10+ standard-library suite adds 36 offline CLI tools for Godot, WoW addons, Rust projects, userscripts, toolchain identity, export profiles, and game-art pipelines. It includes scene/resource validators, palette and atlas tools, audio processing and bus contracts, Blender preflight, asset batching, dependency/orphan review, SpriteFrames generation and synchronization, shader/material audits, artifact-size reporting, headless Godot probes, userscript metadata checks, PATH/toolchain drift locks, and plan-first local WoW addon packaging. It has no added package dependencies or telemetry. Optional Blender, ffmpeg, oxipng, and Godot integrations require an explicitly selected local executable path; none are downloaded or auto-installed. Start with [AGENT_GUIDE.md](../AGENT_GUIDE.md) for cross-domain routing, then use [ai_tools/README.md](../ai_tools/README.md) for Python command details, schemas, limits, and safety notes.

### Example: plan a local WoW addon ZIP

The dispatcher emits JSON by default. The packager first produces a read-only file plan; inspect `files[]`, then rerun with `--apply` to create a new ZIP at the selected destination:

```powershell
$Addon = 'C:\Projects\ExampleAddon'
$Output = Join-Path $env:TEMP 'ExampleAddon-review.zip'
py -3 -m ai_tools wow-addon-packager "$Addon" --interface 110200 --include 'art/icon.tga' --output "$Output"
# After reviewing the plan and file list:
py -3 -m ai_tools wow-addon-packager "$Addon" --interface 110200 --include 'art/icon.tga' --output "$Output" --apply
```

It includes only the selected TOC, its statically listed/XML-loaded files, and exact `--include` paths. It does not execute Lua, fetch `.pkgmeta` externals, install into a client folder, or publish. See the [packager guide](../ai_tools/tools/wow-addon-packager/README.md) and the [shared report schema](../schemas/agent-tool-result-v1.schema.json) for details.

## PowerShell and .NET version matrix

One row per exception. Everything not listed here needs only the baseline.

| Helper | Min pwsh | Min .NET | Notes |
| --- | --- | --- | --- |
| All core helpers (baseline) | 7.0 | .NET Core 3.1-era runtime shipped with pwsh 7.0 | Windows PowerShell 5.1 is **not** supported for host helpers |
| `Get-PolicyDiagnostics.ps1` | 7.1 | 5 | Higher minimum for the .NET APIs it uses |
| `Invoke-ParserFuzz.ps1` | 7.1 | 5 | Same |
| `Find-PrivateData.ps1` | 7.1 | 5 | Same |
| `Compare-UiSnapshot.ps1` | 7.1 | 5 | Same |
| `Compare-ManagedApi.ps1` | 7.1 | 5 | Same |
| `Test-GameAssets.ps1` | 7.1 | 5 | Same |
| `Invoke-GameplayReplay.ps1` | 7.1 | 5 | Same |
| `Invoke-AndroidLifecycle.ps1` | 7.1 | 5 | Same |
| `New-WowDiagnosticsAddon.ps1` | 7.1 | 5 | Same |
| `resources/Test-MediaAttribution.ps1` | 7.1 | 5 | Same |
| `Manage-CrashSymbolVault.ps1` | 7.3 | 7 | Higher minimum for the .NET APIs it uses |
| `tools/lua-5.1.5/Build-Lua.ps1` | 7.3 | 7 | Same |
| UIA sidecar (used by `Test-WindowsUi.ps1`) | Windows PowerShell 5.1 (installed) | .NET Framework | The one 5.1 component; it is a sidecar, not a host helper |
| Installer lab guest runner | Windows PowerShell 5.1 | .NET Framework | Runs inside Windows Sandbox, not on the host |

The same data lives in machine-readable form in `toolkit.json` under
`requires.powerShellByHelper`. For the bundled .NET versions and currently supported
releases, see the [PowerShell support lifecycle](https://learn.microsoft.com/powershell/scripting/install/powershell-support-lifecycle).

Use [aitools ctxslice, ctxroute and ctxstats](https://github.com/SeanShaffer88/aitools/blob/main/docs/CTXSLICE.md) for bounded local code and diagnostic packets. The router plans only and never sends a packet or applies a change.

Use [aitools Toolbox run controls](https://github.com/SeanShaffer88/aitools/blob/main/docs/TOOLBOX-RUN-CONTROLS.md) to check proposed changes without editing source, preview a release, and keep local audit records. A plan does not start a build or publish.

Use [aitools Git task work areas](https://github.com/SeanShaffer88/aitools/blob/main/docs/TOOLBOX-GIT-TASK.md) to preview and create a separate local Git work area. The tool prepares local review notes without a push or pull request.

Use the aitools [separate workers](https://github.com/SeanShaffer88/aitools/blob/main/docs/TOOLBOX-WORKERS.md), [local draft review](https://github.com/SeanShaffer88/aitools/blob/main/docs/TOOLBOX-DRAFT-REVIEW.md), and [changed-file check planner](https://github.com/SeanShaffer88/aitools/blob/main/docs/TOOLBOX-CHECK-PLAN.md) for bounded local work. These tools do not replace required project tests.

Use [the aitools PortableProof and sandbox fixtures](https://github.com/SeanShaffer88/aitools/blob/main/docs/TOOLBOX-PORTABLE-PROOF.md) to record portable app changes and check that a disposable Linux build job cannot write to its test mount. These are separate checks; neither replaces a Windows installer test.

Use [the aitools candidate syntax check](https://github.com/SeanShaffer88/aitools/blob/main/docs/TOOLBOX-CANDIDATE-CHECK.md) to prepare one reviewed Python change for the sandbox. Keep networking off and do not mount DevTools. A syntax check does not run the code or replace project tests.

Use the [aitools queue restart guide](https://github.com/SeanShaffer88/aitools/blob/main/docs/TOOLBOX-QUEUE.md#restart-a-reviewed-read-only-queue) to review a new run after a read-only queue stops. Keep the old lease and its receipts. The synthetic test does not prove recovery after power loss.

### Desktop wrapper integration checks

Use the [aitools desktop wrapper smoke guide](https://github.com/SeanShaffer88/aitools/blob/tools/desktop-wrapper-qualification/docs/DESKTOP-WRAPPER-SMOKE.md)
for the reusable Android, Docker, and Ollama checks. It links to [the reviewed draft](https://github.com/SeanShaffer88/aitools/pull/89).
Do not duplicate the harness here.

Windows 11 evidence: DroidForge built, installed, launched and removed a
synthetic Gradle app on an isolated emulator. DockLite built and ran an
owned temporary container, read its logs, then removed the test resources.
ModelShed listed an existing Ollama installation and completed a one-shot
prompt with an installed model. The tests do not cover physical Android
devices, unrelated containers, new-model downloads, or other host setups.

### Utility release qualification examples

See [the aitools utility release qualification examples](https://github.com/SeanShaffer88/aitools/blob/main/docs/LOCAL-TOOLBOX.md#utility-release-qualification-examples)
for the verified smoke-test methods and their limits. Keep this evidence in
aitools rather than duplicating it here.
