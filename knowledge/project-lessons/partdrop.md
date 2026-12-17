# PartDrop v0.2.0 — developer notes

## Problems

- The extraction code lived in the WPF app project. A test project that references a WPF app cannot run without Windows. Unit tests had no clean target.
- The app targeted .NET 10. The code used no .NET 10-only APIs, so the preview-era target gave no benefit.
- The old smoke test project referenced the app. It carried the same Windows lock.
- The XAML file named the `MediaImage` type without an assembly. The build failed after the type moved to the core library.
- A test entry with 101 MB of zeros and no compression filled temp storage. Large test data needs compression.
- The local VM test host did not connect for `dotnet test`. The xUnit console runner, copied into the test output folder and run from there, worked.
- The GitHub connector cannot write `.github/workflows/*`. It returns 403. Workflow files must land through the GitHub upload page.

## Solutions

- Moved `PptxExtractor` and its records to a new plain .NET 8 library, `PartDrop.Core`. The app, xUnit tests, and smoke tests all reference it.
- Retargeted the app to `net8.0-windows10.0.19041.0`. .NET 8 is a long-term support release.
- Added `;assembly=PartDrop.Core` to the XAML type namespace.
- Added a ZIP expansion guard: a part past 10 MB that expands to more than 100 times its stored size stops the inspection. Both limits are named constants. The guard runs on inspection and again on export reads.
- Skipped media parts whose path holds a parent (`..`) segment.
- Turned on Roslyn analyzers (`latest-recommended`), code style in build, and warnings as errors in the core and test projects. Fixed the core findings in code (static reserved-name set, concrete collection types).
- Test method names keep the `Method_Scenario_Result` pattern. CA1707 is off for the test project only, set in `.editorconfig`.
- Pinned line endings with `.gitattributes` (`eol=lf`) and `.editorconfig`. CI on Windows and local builds then agree on format.

## Traps

- `dotnet format` and multi-line edits: files use LF. An edit tool that expects CRLF fails to match. Check the real line endings before a scripted edit.
- A size test can pass for the wrong reason: a compressed oversized entry trips the expansion guard before the size cap. Both paths throw the same error type. Keep one stored (uncompressed) large-entry case in mind when a test must prove the size cap alone.
- SDK 10 builds .NET 8 targets fine. A green CI run under the old workflow does not prove the SDK pin changed. Read the workflow file, not only the check result.
- vstest on this VM can time out even when the tests are sound. Use the xUnit console runner from the test output folder before you doubt the tests.

## v0.2.1 — Setup.exe + .paf.exe packaging

### Problems

- The v0.2.0 release shipped only a plain ZIP. SEAN's standing release shape is Setup.exe + .paf.exe + SHA256SUMS.txt.
- The GitHub connector cannot write binary files. `push_files` accepts UTF-8 text only, so the PAF icon set and banner cannot land through the connector. They land through the GitHub upload page, like workflow files.
- makensis on this Linux VM dies with a bus error while processing a script. Two builds (the apt NSIS 3.09 and a cached NSIS 3.0.4.1) crash the same way. The script text parses — an early run reached the payload `File` line and reported a normal script error — but no local compile finishes. Windows CI is the NSIS proof on this project.
- The apt NSIS install also landed in stages: the package set up minutes after the install command returned. Check `makensis -VERSION` in a fresh command before trusting an install result.

### Solutions

- NSIS installer (`installer/PartDrop.nsi`): per-user, Start Menu + Desktop shortcuts, uninstaller, Add/Remove entry. The workflow passes absolute payload and output paths as defines; a relative payload path resolved against the wrong folder in a local test and found no files.
- PAF via the shared build only. `packaging/build-paf.ps1` is a thin wrapper: it fetches the shared tools from DevTools at the commit pinned in `packaging/portableapps.json` (34ad1cc), holds each file to its recorded size + SHA-256, does the same for the Installer 3.9.26 and Launcher 2.2.9 packages, stages the tree, stamps versions into the staged appinfo.ini, and invokes the shared `build-paf.ps1`. The local DevTools pinned tree hash-matched the pin exactly, which made the pin check fast to trust.
- appinfo.ini: PackageVersion is 4-part (0.2.1.0), DisplayVersion is 3-part (0.2.1) and names the output `PartDropPortable_0.2.1.paf.exe`. `appicon.ico` is a byte copy of the app icon (hash-checked), so installer and launcher icons match the app. Banner is a 164x314 BMP in the app navy with the app art and name, generated from the app ICO frames with PIL; the 16/32/48/128 PNGs come from the ICO's native frames, not resizes.
- The app writes no registry keys and no settings files. The launcher INI carries temp cleanup only (`CleanTemp` + a `DirectoriesCleanupIfEmpty` entry for `%TEMP%\PartDrop`). Do not invent registry sections for a stateless app.
- The release workflow guards the version four ways (tag, Directory.Build.props, CHANGELOG section, appinfo.ini DisplayVersion) before any packaging step runs.

### Traps

- The release-mode preflight gates on tree pieces (`help.html`, `appicon.ico`, 16/32 px PNGs). A missing piece can hang the unattended wizard instead of failing fast. Run `check-package.py --release` on the tree first; it passes cross-platform.
- A sibling's wrapper shape is the proven route, but the shared build still owns the build. Copy the wrapper pattern, never the shared script.
- The CalcDex reference clone tripped an execution-risk check on this VM. The same facts were recovered through the connector search and public raw file reads. Prefer those routes for sibling recon.

## v0.2.2 — PAF read-back banner failure (2026-12-13)

### Problem

The v0.2.1 Release run failed at the portable step. The PAF built and extracted. The preflight passed. The launcher was generated. The read-back check then failed: `--banner file not found: <temp staging>\PartDropPortable\Other\Source\PortableApps.comInstaller.bmp`, and the shared build stopped with "Read-back check failed. The package is not verified." No 0.2.1 release shipped.

### Root cause

The installer wizard deletes tree-side bitmaps before it compiles. This is docs/21 trap 1 and docs/24 class 1 in this repo. The PartDrop wrapper passed no `-Banner`, so the shared build used its default: the banner inside the staged package tree. The wizard deleted that file during the build. At read-back time the source banner path was gone, so the check failed on a good package. The banner file itself was sound (real BMP, 164x314, 24-bit). ListPad never hit this because its flow builds the tree with CrimsonInstall and drives the installer directly; it does not use the shared build's read-back with an in-tree banner path.

### Fix

The wrapper keeps the banner copy outside the package tree. `packaging/build-paf.ps1` copies `Other\Source\PortableApps.comInstaller.bmp` from the staged tree to the staging folder (a sibling of the tree), and passes that copy to the shared build with `-Banner`. The in-tree copy stays for the preflight. The out-of-tree copy survives the wizard, so the read-back hash comparison runs as designed. The read-back check was not weakened. The shared tools were not forked or edited. Shipped as PartDrop v0.2.2 (PR #5).

### Trap for the next project

Any wrapper that lets the shared build default its banner to the in-tree path will fail the same way at release time. Pass `-Banner` with a path outside the package tree from the first version. A PR proof build of the real .paf.exe would have caught this before the release run (docs/24 class 11); PartDrop's CI still has no PAF proof build, so the release run remains the first full Windows run of the wrapper.
