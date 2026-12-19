# Protect source files in batch tools

Four Python CLI tools exposed different ways output names could replace source data. A path spelling alone does not determine whether two paths refer to the same file. Check file identity where the filesystem provides it. Keep each image glob step's destinations separate from its inputs and from one another before writing. In-place refusal, valid output, and a failed encoder that leaves an old output in place are separate checks.

For encoders, write a temporary file in the destination directory and replace the distinct destination only after success. Do not call a per-file replacement a transaction for the full batch. Run all verification with generated inputs, install the exact candidate wheel in a test environment, and invoke its actual command.

For release notes, use the [aitools checker and its test cases](https://github.com/SeanShaffer88/aitools/pull/83). The four adoption examples are [PixBatch](https://github.com/SeanShaffer88/PixBatch/pull/1), [SvgForge](https://github.com/SeanShaffer88/SvgForge/pull/1), [WaveScrub](https://github.com/SeanShaffer88/WaveScrub/pull/1), and [ReportForge](https://github.com/SeanShaffer88/ReportForge/pull/1). Their release workflows verify the checker digest, package version and changelog, and build from the specific tag into a draft. [Private project proof](https://github.com/SeanShaffer88/ProjectHandbook/blob/closeout/four-cli-1-0-1/projects/cli-utilities-release-2026-12-18.md) records the Windows scope.

## Published evidence

All four 1.0.1 releases are live. Each tagged tree matched the checked PR tree. The exact draft wheels passed an installed CLI check on Windows. The public assets matched the draft sizes and SHA-256 digests. The ZIP comment matched the tag commit, and its bundled wheel and source distribution matched the separate assets. Each ZIP was copied and verified in MyApps. No older MyApps folders for these four projects existed.

## Toolbox activation

Activated the four 1.0.1 core CLI routes in Toolbox 0.14.1 on Windows 11 x64. Reused the exact release wheels and matched the tested dependency versions on the existing Python 3.14.11 x64. Installed from the isolated hash-locked wheel set without an index. No system Python, PATH, shortcut, or optional Cairo dependency changed.

Quick Check passed with 34 pinned commands. Direct and active Toolbox output matched for generated image resize, SVG creation, audio normalization, and Markdown rendering. Source bytes stayed intact. A substituted stale pin was refused before output, and optional SVG raster export returned its dependency error without writing a file. Prior launcher and config remain available for rollback. The [reusable fixture harness](https://github.com/SeanShaffer88/aitools/pull/85) is in a draft PR.

## DroidForge and GitBench

Built dependency-free local wheels from the verified public 1.0.0 ZIPs. Wheel runtime files matched the release sources byte for byte. The Toolbox routes pin the local Git and ADB executable paths. Quick Check passed with 36 pinned commands. GitBench status did not modify the disposable repository. DroidForge inspected a synthetic project, found the existing ADB, and passed assembleDebug to a stub Gradle wrapper. No real Android build, device install, or repository changes ran. DroidForge's release test fixture originally missed the Windows wrapper name; adding that marker in scratch made all 18 simulated tests pass without a product change. The [shared smoke harness draft](https://github.com/SeanShaffer88/aitools/pull/85) includes both routes.

## OcrBatch Toolbox intake

Muse’s 1.0.0 close-out described mocked engine tests. The 1.0.0 runner could replace a source scan specified as the output or one of two transcripts with the same name. Toolbox instead uses the exact hosted candidate from [OcrBatch PR #1](https://github.com/SeanShaffer88/OcrBatch/pull/1), staged as 1.0.1. It refuses existing output and checks batch names before writing. Windows and Linux checks passed. The active launcher used the pinned installed Tesseract 5.4.0 and English language data. OCR of generated scans, batch outputs, unchanged source hashes, existing-output refusal, and duplicate refusal all passed. Quick Check passed with 37 pinned commands. [Reusable fixture](https://github.com/SeanShaffer88/aitools/pull/85). No public OcrBatch release or Tesseract installation changed.

## OcrBatch 1.0.1 release

[Version 1.0.1](https://github.com/SeanShaffer88/OcrBatch/releases/tag/v1.0.1) publishes the overwrite protection and batch-name check. The tag matches the tested source tree. [Tagged Windows and Linux tests](https://github.com/SeanShaffer88/OcrBatch/actions/runs/50323586791) and the [release build](https://github.com/SeanShaffer88/OcrBatch/actions/runs/50323586857) passed. The exact release wheel passed real English OCR on Windows with generated scans. The active Toolbox route passed the same single-scan, batch and overwrite checks. Public assets matched the staged hashes. The test did not cover other OCR languages.

## SvgForge Windows export

Toolbox enables PNG and PDF exports with SvgForge 1.0.1, CairoSVG 2.9.1 and the locally scoped Cairo 1.18.6 runtime. PNG dimensions, color and transparency matched. Poppler rendered the PDF to the expected dimensions and colors. Core SVG generation and source overwrite refusal passed. After switching the launcher, Quick Check verified 37 tools and 24 child pins. Real English OcrBatch still passed. No system PATH or SvgForge release changed. The old launcher remains available for rollback. [Reusable fixture and limits](https://github.com/SeanShaffer88/aitools/pull/85).

## DockLite read-only intake

The active Windows Toolbox exposes DockLite 1.0.0 for info, ps, ps --all, and images against the local Docker Desktop Linux engine. The Docker executable and release-source files are pinned. The inventory matched direct Docker queries, other commands were refused before dispatch, and Quick Check verified 38 tools and 24 child pins. [Reusable fixture and limits](https://github.com/SeanShaffer88/aitools/pull/85).

The original mock suite found real Docker on Windows because its fake was a Unix shell file. Docker events showed the test created a temporary container and images; those resources were removed by verified identity. No existing containers were stopped or removed; the build cache was not pruned. The [test isolation draft](https://github.com/SeanShaffer88/DockLite/pull/1) replaces the fallback-prone fixture. All 23 corrected tests passed locally with an unreachable Docker endpoint. No new release was made.

## ModelShed read-only intake

Windows Toolbox now exposes only ModelShed 1.0.0 info and list against local Ollama. The released ZIP SHA-256 is 8b45d098cdbe301b0a02b4625692b69486355453736bdecc48b8311882b4b162. The active route matched Ollama's version and all six model rows. Before-and-after model names, digests, and sizes matched. The route rejected other commands and refused an unexpected package file. Quick Check verified 39 tools and 24 child pins. The upstream mutation tests were not run on this host. No models were downloaded, run, imported, or removed. [Reusable read-only fixture](https://github.com/SeanShaffer88/aitools/pull/85).

## DockLite fixture fix merged

[DockLite PR #1](https://github.com/SeanShaffer88/DockLite/pull/1) merged as fffcbc0520531dc0d2bd37d82ccc0c56aef9243e. The merged tree matches the checked PR tree. The 23 tests passed again locally on Windows with an unreachable Docker endpoint. The earlier PR Windows and Linux CI passed before the reported billing block. Only tests and the CI matrix changed; the 1.0.0 release and the active Toolbox route stay unchanged.

## Windows Installer lookup versus registry layout

An installed per-user MSI can have an Add/Remove Programs entry under the machine hive even when its payload belongs to the current user. Resolve MSI product context and name with Windows Installer before offering removal. Verify cancellation, successful removal, and preservation of an unrelated file in a disposable guest. [Synthetic MSI test fixture](https://github.com/SeanShaffer88/aitools/pull/85).

## Native app size and startup evidence

Compare raw executable sizes, not installer and ZIP sizes. For a native desktop app, record time from process launch to a populated list, then report both working set and private memory after a fixed idle delay. Use a disposable guest with known input and label one run as a sample. [Measurement fixture](https://github.com/SeanShaffer88/aitools/pull/85).

## Synthetic Windows registry export round trip

Do not assume a text export can be restored. Use the [synthetic registry round-trip fixture](https://github.com/SeanShaffer88/aitools/blob/814f99b/harnesses/testing/registry-export-roundtrip/README.md) to check a String, DWORD, and Binary value through the Windows importer. The fixture redirects only its known synthetic key to a unique current-user key and rejects extra sections. The local Windows test passed; it does not validate real uninstall entries, nested keys, permissions, or the 32-bit view. Keep the code in aitools.
