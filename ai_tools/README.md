# AI-native Developer Utilities

Twenty-two local CLI helpers for Godot, WoW addons, Rust/general project maintenance, and game-art pipelines. The suite uses Python 3.10+ and the standard library only; no package install, telemetry, or network service is built in. Optional Blender and ffmpeg integrations require an explicit local executable path and are never downloaded or auto-selected. The repository's existing PowerShell tools remain unchanged.

From the repository root on Windows 11 x64:

```powershell
py -3 -m ai_tools --help
py -3 -m ai_tools scene-diff .\old.tscn .\new.tscn --project C:\Projects\Game
```

Each command defaults to compact JSON (`schemaVersion: 1`) and supports `--text` where applicable. The individual command guides describe arguments, output fields, examples, and limitations.

| Command | Guide | Purpose |
| --- | --- | --- |
| `scene-diff` | [SceneDiff](tools/scene-diff/README.md) | Compare Godot text scenes/resources and literal resource paths |
| `asset-health-guard` | [AssetHealthGuard](tools/asset-health-guard/README.md) | Find missing references, large assets, unreferenced audio, implicit collision settings |
| `signal-flow-spy` | [SignalFlowSpy](tools/signal-flow-spy/README.md) | Index static GDScript/C# signal declarations and uses |
| `godot-test-harness` | [GTHarness](tools/godot-test-harness/README.md) | Run an explicitly acknowledged headless Godot test script |
| `input-map-auditor` | [InputMapAuditor](tools/input-map-auditor/README.md) | Compare static script input actions with `project.godot` |
| `state-time-machine-validator` | [StateTimeMachineValidator](tools/state-time-machine-validator/README.md) | Validate JSON state graphs and save schema versions |
| `toc-manifest-linter` | [TocManifestLinter](tools/toc-manifest-linter/README.md) | Check WoW TOC metadata, target interface, and listed files |
| `addon-memory-taint-auditor` | [AddonMemoryTaintAuditor](tools/addon-memory-taint-auditor/README.md) | Flag Lua patterns needing secure-execution review |
| `saved-variables-inspector` | [SavedVariablesInspector](tools/saved-variables-inspector/README.md) | Parse a safe SavedVariables table-literal subset without Lua execution |
| `addon-api-compat-checker` | [AddonApiCompatChecker](tools/addon-api-compat-checker/README.md) | Search against a small, advisory API compatibility catalog |
| `cargo-semantic-lint` | [CargoSemanticLint](tools/cargo-semantic-lint/README.md) | Run offline Cargo check/clippy and prioritize rustc diagnostics |
| `module-dep-graph` | [ModuleDepGraph](tools/module-dep-graph/README.md) | Approximate Rust module/import graph and cycle scan |
| `export-matrix` | [ExportMatrix](tools/export-matrix/README.md) | Validate declared export profiles without building/signing |
| `portable-env-auditor` | [PortableEnvAuditor](tools/portable-env-auditor/README.md) | Find source markers for network, telemetry, and broad writes |
| `release-manifest-gen` | [ReleaseManifestGen](tools/release-manifest-gen/README.md) | Generate SHA-256 manifest text and x64 release-name suggestions |
| `palette-value-auditor` | [PaletteValueAuditor](tools/palette-value-auditor/README.md) | Audit PNG/BMP pixel art against a declared palette and value thresholds; optionally snap and make triptych diffs |
| `blender-export-preflight` | [BlenderExportPreflight](tools/blender-export-preflight/README.md) | Headless .blend transform/topology/material/action/unit checks; optionally save a cleaned copy or export GLB/FBX |
| `audio-stem-polisher` | [AudioStemPolisher](tools/audio-stem-polisher/README.md) | Trim/fade/loop and RMS-normalize PCM WAV; explicitly selected ffmpeg adds OGG, other input formats, and EBU loudnorm |
| `atlas-bleed-checker` | [AtlasBleedChecker](tools/atlas-bleed-checker/README.md) | Inspect declared tile grids/gutters and optionally extrude edge pixels with JSON atlas metadata |
| `scene-prefab-sweeper` | [ScenePrefabSweeper](tools/scene-prefab-sweeper/README.md) | Find static Godot/Unity/Blender references, broken links, and potential orphans; hash-verify quarantine moves |
| `spriteframes-generator` | [SpriteFramesGenerator](tools/spriteframes-generator/README.md) | Render Blender/GLB models from fixed directions and pack PNG, atlas JSON, and a Godot SpriteFrames .tres |
| `render-stylizer` | [RenderStylizer](tools/render-stylizer/README.md) | Deterministically downscale, posterize edges, and/or snap rendered PNG/BMP frames to a fixed palette |

## Output and safety

Most commands return exit `0` for a clean check, `2` for reported findings or a failed child, and `125` for invalid/setup/refused input. The command-specific guide is authoritative where it documents a more specific exit behavior. Results label the scanned scope; static checks are not proof of runtime behavior.

Read-only scanners do not modify their inputs. GTHarness runs project code, Cargo writes build output, and ReleaseManifestGen writes only when given `--output`. GTHarness requires `--allow-project-code`; CargoSemanticLint requires `--allow-build-scripts`. Those options acknowledge that Godot code, Cargo build scripts, and proc macros execute with the caller's permissions; they are not sandboxes. Cargo checks force Cargo offline mode. The new image/audio generators require a new output directory and never overwrite source assets. Audio's built-in path handles uncompressed PCM WAV with RMS dBFS normalization; it is not an EBU R128 meter. `--target-lufs`, non-WAV decoding, and OGG encoding require an explicitly supplied ffmpeg executable. Blender commands require an explicit executable, run checked-in scripts with `--disable-autoexec`, and write cleanup/export results only to a new output directory; opening files in Blender is still not a security sandbox. ScenePrefabSweeper's orphan list is heuristic because dynamic loads are not statically resolvable. Quarantine is plan-only unless `--apply` is specified; applied files are copied, hash/size verified, then moved (never deleted), and the manifest is retained. Review file paths and child output before sharing JSON, since local project details may be sensitive.

Windows ARM64, Android ARM64, and Linux ARM64 targets are intentionally not included. ExportMatrix accepts only `windows-x64`, `android-x86_64`, and `linux-x64`; it validates declarations but does not build artifacts or manage keys.

## Tests

Run the offline smoke suite from the repository root:

```powershell
py -3 -m unittest -v tests.test_ai_tools
```

The tests use checked-in synthetic fixtures and temporary output paths. They do not launch Godot, Blender, ffmpeg, Cargo, Lua, or a WoW client; Blender is mocked, and no dependency is downloaded.
