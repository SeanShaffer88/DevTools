# Verification status — 2026-11-29

This is the finite unattended verification ledger for the original DevTools resources. A passing sample qualifies its named inputs, host and adapter; it does not qualify every upstream feature or dependency graph. Historical receipts remain historical. No audio playback/capture, device setting changes, global clipboard actions, installers, VM activation or account setup were performed in this campaign.

## Completed and reused evidence

| Area | Observed result | Scope and reproduction entry point |
|---|---|---|
| Binary/addon inspection | 36 checks passed, no skips | `pwsh -NoProfile -File tests/Test-BinaryAddon.ps1 -WorkRoot <existing-external-root> -EvidenceDirectory <existing-external-evidence>`; synthetic PE/TOC and read-only OS image inspection, no inspected DLL loading |
| WatchKit | 45 tests; explicit native Windows backend field passed; fmt/Clippy passed | `cargo test --locked --offline --manifest-path windevkit/kits/WatchKit/Cargo.toml`; native test asserts backend, owned CRUD/rename, cache invalidation, zero polling scans and bounded joined shutdown; forced polling negative fails |
| UiProbeKit and Windows sample | 22 independent DLL checks; 14 local tests passed, one deliberately filtered | [Owned fixture runner](../windevkit/kits/UiProbeKit/tests/native_field.py) consumes a packed DLL, observes canonical sample Count increment/clean close, Value/Toggle/Focus feedback and stale-target failure. Local desktop-enumeration test was excluded for privacy; isolated CI covers the full suite. No unrelated UI trees/titles, global input or screenshots |
| FileMetaKit | 23 independent DLL checks; 21 suite tests passed | [Owned metadata runner](../windevkit/kits/FileMetaKit/tests/native_field.py): Unicode paths, original PNG/MP3 metadata, exact backups, CRC/image/frame preservation, staging cleanup and failure/recovery controls; no playback |
| InstanceKit | 17 independent DLL checks; 22 suite tests passed | [Two-process runner](../windevkit/kits/InstanceKit/tests/native_field.py): fresh local namespace, Unicode forward/queue ACK, polling, size limit, release/reacquire and unavailable-pipe timeout; no existing applications |
| SignKit | 5 independent DLL checks; 17 suite tests passed | [Read-only runner](../windevkit/kits/SignKit/tests/native_field.py): selected embedded-signed Windows Explorer trusted under cache-only policy, owned unsigned negative, OS file unchanged. Shared actual factory policy/mapping tests pass; removing cache-only flag fails its regression test |
| Godot graphical physics | 10 checks passed | [Graphical gate](samples/graphical-godot/README.md), Godot 4.7.2/OpenGL compatibility/RTX 5050: original scene viewport, pause/resume/reset and clean quit. Dummy audio; injected engine input is not physical keyboard proof |
| Chrome/local web, userscript/style, font/icon | 31 browser checks and 3 preflight tests passed | [Browser gate](samples/browser-runtime/README.md), Chrome 158: focus/dialog Escape/restoration, local languages, safe text, CSS zoom/media emulation, original DOM/CSS integration and local font/SVG rendering. No installed userscript/style manager or screen-reader certification |
| Blender GPU and interchange | CUDA render and separate-process GLB reimport passed | [Blender gate](dcc-resources/editor-integration/blender/README.md), Blender 5.3.0/RTX 5050 CUDA only: original cube glTF→GLB, bounds/triangles/PBR color, finite nonuniform 32×32 pixels; CPU/OptiX disabled for that render |
| Godot toolbox | 103 suite assertions, 4 positive CLIs, 5 expected rejection exits (2), 23 editor checks passed; 2 runner preflight tests passed | [Toolbox gate](../godot/toolbox/tests/HOST-VERIFICATION.md), Godot 4.7.2: nine actual dock instances, selected dock handlers, disable/re-enable/recovery; Dummy audio and owned self-contained editor profile |
| Existing WinDevKit matrix | 36 kits plus win-common: 37 jobs passed at commit `242b0f5` | [Baseline Windows CI](https://github.com/SeanShaffer88/DevTools/actions/runs/46298344520). This is baseline suite/build/interoperability evidence; new changes still require their applicable PR checks |
| Original OCI rootfs | Restricted Linux Docker rootfs execution passed; unchanged inputs reused | [Actual CI run](https://github.com/SeanShaffer88/DevTools/actions/runs/46296224585), original hello fixture, network none/read-only rootfs. Direct OCI-layout import and local Windows Docker/WSL remain unverified |
| Saved acquisitions | Prior full 70-archive verification reused for unchanged inventory, verifier and payload inputs from `52362517` through campaign base `873aa884` | Inventory contains 20 payload recipe IDs; acquisition metadata declares 19 recipe groups. These count different records. No fresh full archive stream is claimed here |
| Prior resources and pilots | Qualified receipts retained | Original PortableApps plugin source closure/ABI, selected C/C++/Lua/TypeScript/Ajv/pytest consumers, Godot 75-check/35-resource import and scoped pilot UI evidence retain their own contracts. Early failures and old-path validation JSON are not rewritten as new runs |

All three newly qualified native DLL kits also passed formatting and Clippy. SignKit now defaults to `WTD_CACHE_ONLY_URL_RETRIEVAL`: unavailable cached chain material stays a platform error with raw status; local untrusted-root rejection is not proof of corrupt signature bytes. No online retry, signing or certificate installation is provided. Revocation checks remain off; this provider policy is not an OS network sandbox.

## Closed saved toolchain checks

The [closed-toolchain adapter](samples/closed-toolchains/README.md) completed its final exact-source replay with exit 0 using saved Gradle 9.9.2, Temurin JDK 21 and the direct saved Dart SDK. Dependency-free Java JAR and Dart VM/AOT Windows executable positive controls passed, with deliberate marker-checked exit-1 negatives. Three boundary tests passed. No repositories, package resolution, Flutter launcher, SDK installation or wrapper download was used.

Restrictions are retained as failures of the restricted operation, not passes: the zero-capability AppContainer Gradle build returned 1 (`getFileStore`), Dart compilation returned 254 (named pipe), and the Dart VM negative crashed with -1073741816. Explicit bounded host fallbacks built the Java JAR and Dart executable successfully and produced the expected Dart VM negative exit 1. **Those host operations are not network-denied.** The Java JAR and generated Dart executable positive/negative consumption ran successfully under the zero-capability runner. Owned process/ACL/profile cleanup checks passed; no crash was accepted as a passing negative. This qualifies only the original dependency-free fixtures, not AGP/Maven, Flutter, pub or arbitrary plugins.

## Acquisition recipe dispositions

All 19 declared groups are accounted for below. Saved bytes/source rights, structural readiness, selected execution and arbitrary consuming-project readiness are distinct.

| Recipe group | Qualified evidence or remaining boundary |
|---|---|
| Windows SDK | Installed explicit MSVC/SDK paths built the selected native kits; vendor redistribution and arbitrary SDK components remain separate |
| .NET/NuGet | Existing installed .NET and bounded owned fixtures; arbitrary offline package closures belong to the consuming project |
| WebView2 | Existing selected pilot/runtime evidence; other architectures/deployment modes remain unqualified |
| Android SDK | Existing offline artifact/build checks; actual device/lifecycle/store delivery requires selected device/project scope |
| Gradle | Saved Gradle/JDK dependency-free Java build passed with explicit host fallback; JAR controls passed under zero-capability runner; AGP/Maven graphs are separate |
| Node/npm | Selected Node/TypeScript/Ajv consumers and original browser integration; arbitrary lock graphs/install scripts are not qualified |
| Rust/Cargo | Installed MSVC toolchain, selected owned DLL consumers and baseline CI; saved source bootstrap and arbitrary crates remain separate |
| Python wheels | Selected saved pytest closure/consumer; native wheel ABI and arbitrary requirements remain project-specific |
| C/C++ packages | Selected packed native consumers; arbitrary vcpkg triplets/download caches are not implied |
| Godot | Exact 4.7.2 headless/graphics/toolbox subsets; .NET, advanced addons and other export targets need their own graphs |
| Flutter/Dart | Direct Dart VM and AOT fixture controls passed; compilation required explicit host fallback. Full Flutter engine/plugin/pub/desktop graphs remain unqualified |
| Browsers | Installed Chrome 158 subset passed; saved derived Mullvad/Firefox browser runtime remains unqualified |
| Userscript manager | Original script DOM subset passed; actual Violentmonkey install, matching, grants and persistent storage remain unverified |
| Userstyle manager | Original style computed rendering passed; Stylus build/install and its missing package graph remain unverified |
| Unity | Existing 6000.6.11f1 Editor/player/native Mixer and selected realtime proof retained; acoustic hold unchanged |
| Unreal | Editor absent/source-restricted; original engine-neutral contracts only; no account/license/engine installation |
| Platform services | Deterministic in-memory original adapters; real store/console/billing services require credentials and explicit service scope |
| Media assets | Selected original Godot imports and Chrome font/icon render passed; arbitrary asset rights/decoders remain separate |
| PortableApps | Existing source/build/ABI subsets; real installer lifecycle, elevation and clean-machine portability remain separate |

## Remaining finite boundaries

- **Acoustic latency: ON HOLD. No active ETA and no accepted estimate.** An independent microphone and controlled physical playback/recording setup are needed before resuming. Physical audibility remains user-confirmed: “I heard the tone.” on 2026-11-29, for one Soundcore Boom 2 Unity playback. This is a human report, not automated/calibrated device certification. See the unchanged [Unity record](dcc-resources/compatibility.json) and [audio observations](dcc-resources/editor-integration/REALTIME-AUDIO.md).
- **Equipment/client/user scope:** live WoW combat/taint/API flavor, Android devices, physical keyboard/touch/gamepad, screen readers/speech, other audio hardware/GPUs/OS versions and cross-machine tests require selected environments. Synthetic events, DOM checks and fixture tests do not close these gaps.
- **Administrator/global state:** installer upgrades/rollback, UAC, drivers, VSS/recovery, real clipboard, shell registration and signing require separate appropriate environments. Generating a lab template is not executing it. No such host changes were made here.
- **Missing project graphs/services/licenses:** arbitrary npm/NuGet/Cargo/pub/Maven/AGP closures, SDK components, Flutter/Unreal/editor targets, userscript/style managers and real platform services remain explicit consuming-project prerequisites.
- **Additional native field/stress work:** baseline CI for other kits does not imply independent host DLL field qualification. Broad file/path/provider/diagnostic workloads, high-contention IPC, 1k/10k-tree benchmarks, maximum-size logs and line coverage were not added to this finite sample campaign. No universal latency, throughput, memory or coverage percentage is claimed.
- **Templates and governance:** all 27 categories have local references; configuration placeholders, release/signing inputs, owner choices and generic all-version checklists are consuming-project work, not failed runtime gates. Provenance and checksums are not universal security, legal or freshness certification.

## Reproduction and maintenance

Read each runner's help/README before use. Opt-in host runners require explicit tool paths, a **new external** work root and their documented acknowledgement. Native consumers require `--trust-owned-code`, the actual release DLL extracted from a DLL/header/license bundle and a bounded child process. Preserve the bundle, command exits, source/artifact hashes and per-check result outside the repository; publish sanitized scope summaries here. Host execution and redirected profiles are not security sandboxes.

```powershell
python development/tools/library.py audit --root .
python development/tools/resource_coverage.py --root .
python -m unittest discover -s development/tests -p 'test_*.py'
```

Refresh the manifest only after reviewing resource changes, then run these existing checks. Passing these checks verifies catalog identities, local references and original fixtures; it does not execute every indexed upstream tool. Preserve dated history and update this ledger only from matching actual evidence.

## Translation resource increment — 2026-12-04

Original translation workflow, brief, glossary and segments plus TMX 1.4b, XLIFF
2.1, singular PO and SRT examples are included. XML tests check well-formedness
and paired template consistency only. No standards-conformance claim is made.

On Python 3.15.2, `python -m unittest discover -s development/tests -p
test_translation_qa.py -v` ran 13 tests successfully with one host symlink skip.
The existing localization suite ran nine tests successfully with one host symlink
skip. Simulated reparse-ancestor rejection passed; real symlink creation was not
permitted by this host. Resource coverage reported 27 categories, ten domains,
126 local references, 37 pack files and 12 JSON files with its SQLite rollback
and locale parity checks passing. `python tests/check_knowledge.py` checked 13
manifests and 963 Markdown files with zero problems.

CSV QA returns fixed reason codes and logical record numbers, without source,
target, context or caller-supplied IDs. Draft status remains review-needed, and
reviewed status is supplied metadata rather than proof of human linguistic review.
No CAT import, engine/model execution, linguistic-quality review, OCR, subtitle
playback, document layout or RTL target rendering was performed for this increment.

After content review and explicit manifest refresh, the full development suite
ran 97 tests successfully with four host symlink skips (exit 0). The initial
full-suite run caught an uppercase new catalog ID; it was corrected to the
required lowercase schema before the passing run.
