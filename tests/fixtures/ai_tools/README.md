# AI utility fixtures

One inert fixture folder per command. Tests use these files to exercise parser, reporting, and safety-gate behavior without downloading dependencies or opening game clients.

| Folder | Exercises |
| --- | --- |
| `scene-diff` | Added node and transform change |
| `asset-health-guard` | Missing `res://` reference |
| `signal-flow-spy` | Declared/emitted signal and unknown scene connection |
| `godot-test-harness` | Project/script paths; test uses Python's invalid-option response, not the Godot script |
| `input-map-auditor` | Missing action and raw key constant |
| `state-time-machine-validator` | Versioned state graph with dangling edge |
| `toc-manifest-linter` | TOC metadata and nested XML-to-Lua load order |
| `wow-addon-packager` | Plan-only and explicit local ZIP packaging from validated TOC/XML loads and declared assets |
| `addon-memory-taint-auditor` | Advisory secure-execution patterns |
| `saved-variables-inspector` | Nested table literal with a comment-like string |
| `addon-api-compat-checker` | One symbol from the advisory catalog |
| `cargo-semantic-lint` | Rustc JSON diagnostic; subprocess is mocked in tests |
| `module-dep-graph` | Two-module import cycle |
| `export-matrix` | Windows x64, Android x86_64, and Linux x64 profiles |
| `portable-env-auditor` | URL marker and broad write path |
| `release-manifest-gen` | Installer/portable naming suggestions and hashes |
| `palette-value-auditor` | Pixel palette/value checks and optional generated PNGs |
| `blender-export-preflight` | Blender response parsing with a mocked child process |
| `audio-stem-polisher` | Local PCM WAV trim, normalization, and loop crossfade |
| `atlas-bleed-checker` | Tile-grid gutter checks and transparent edge extrusion |
| `scene-prefab-sweeper` | Broken resource/orphan checks and explicit quarantine behavior |
| `spriteframes-generator` | SpriteFrames resource text serialization |
| `render-stylizer` | Deterministic pixel-art transform |
| `asset-batch-processor` | Padded sprite-sheet grid and lossless local PNG output |
| `godot-uid-cache-auditor` | UID/import references and report-only unclaimed cache files |
| `autoload-signal-graph-validator` | Instanced child-scene paths, autoload and signal findings |
| `headless-determinism-auditor` | Project-code acknowledgement gate and snapshot protocol parser; Godot is not launched |
| `shader-pipeline-budget-checker` | Static material/shader signature estimate |
| `node-leak-snapshotter` | Project-code acknowledgement gate and weak-reference protocol parser; Godot is not launched |
| `export-preset-integrity-linter` | Reachable-resource exclusions, unmatched filters, and Android ID check |
| `build-artifact-size-reporter` | Directory attribution, synthetic PCK index, and platform budget |
| `spriteframes-sync-validator` | SpriteFrames contract, default-name, script, and AnimationPlayer checks |
| `audio-bus-contract-checker` | Bus/loudness contract checks; ffmpeg measurement subprocess is mocked |
| `material-default-auditor` | Material map deviations and opt-in standalone `.tres` output |
| `toolchain-lock` | PATH/tool identity capture, drift, overwrite refusal, and PE parsing |
| `userscript-metadata-checker` | Safe metadata and advisory userscript risk patterns |

These are synthetic parser fixtures. Tests do not launch Godot, Blender, ffmpeg, Cargo, Lua, or a WoW client; external measurements/runtimes are mocked or gated. The fixtures do not certify engine/runtime behavior.
