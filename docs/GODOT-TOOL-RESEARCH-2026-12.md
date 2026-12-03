# Godot tool research log — 2026-12-03

Scope: identify high-value gaps for Godot game development that fit this
repository (offline, standard-library-only Python `ai_tools`, or GDScript in
`godot/toolbox/`), record every external project considered with its source and
license, and state what was selected and why. No external code was copied into
this repository; all three added tools are original implementations written
against the documented Godot file formats.

## Method

1. Inventoried existing coverage to avoid duplication:
   - `godot/toolbox/` — nine GDScript editor addons (visual regression, time
     machine, responsive UI, asset health, dialogue/quest, network sim, scene
     search, accessibility, export doctor).
   - `ai_tools/` — 36 Python commands, including Godot scene diff, asset health
     guard, signal flow spy, input map auditor, UID cache auditor, autoload
     signal graph validator, shader budget, node leak snapshotter, export preset
     integrity, build artifact size, SpriteFrames sync, audio bus contract,
     material default auditor, plus the art pipeline tools.
   - `godot/3d-to-2d/` — sprite bake/pack/anchor-pivot pipelines.
2. Searched official Godot documentation and community tools for needs across
   editor productivity, project organization, asset workflows, debugging,
   testing, build/export automation, and runtime utilities.
3. Selected gaps that are (a) not already covered here, (b) not well covered by
   Godot itself, (c) solvable with a narrow, static, offline check, and (d)
   verifiable in this environment.

## Environment constraint that shaped selection

No Godot binary is installed in the working sandbox, and Godot release assets
cannot be downloaded here (GitHub release downloads redirect to
`objects.githubusercontent.com`, which is outside the allowed network hosts).
The toolbox's own `PROJECT_RULES.md` requires a real test run before claiming a
Godot version works, and its test gate (`godot/toolbox/tests/run_tests.sh`)
needs a Godot binary. New GDScript addons therefore could not be runtime
verified here. The three selected tools are Python `ai_tools` commands (an
established repository language, standard library only), fully exercised by the
offline `tests/test_ai_tools.py` suite on Python 3.11.

## Gaps selected

| Gap | Why it matters | New command |
| --- | --- | --- |
| Localization handoff QA | Godot's CSV importer is silent about BOMs, duplicate keys, bad locale tags, and placeholder drift; a dropped `{name}` or `%d` reaches players as broken text. Nothing in this repo touches translations. | `translation-csv-auditor` |
| Collision layer/mask matrix | Layer/mask bitmasks fail silently ("why doesn't my bullet hit?"). The repo only flags *implicit* defaults (`asset-health-guard`); no tool builds the occupant/scanner matrix or catches dead masks and raycast area opt-in mistakes. | `collision-layer-auditor` |
| AnimationPlayer track integrity | Track paths are strings resolved at runtime; renamed nodes/properties fail silently (Godot issue #72131). `spriteframes-sync-validator` only checks SpriteFrames `:animation` names, not track node paths, legacy property names, method tracks, or requested animation names. | `animation-track-auditor` |

## External projects and samples considered

All were read for ideas and scope only. **None were copied.** Licenses were
checked on 2026-12-03 (GitHub API `license.spdx_id` unless noted).

| Project | Source | License | Compatibility / scope | Disposition |
| --- | --- | --- | --- | --- |
| Stele | https://github.com/Reshiramoo/stele | MIT | Godot 4.6+ editor dock; Poedit-style CSV translation editor with as-you-type checks (placeholders, BBCode, whitespace, duplicate keys). | Not copied. Editor-only and 4.6+; our tool is a headless CI/handoff auditor for any Godot 4.x CSV. Check *categories* informed scope; implementation is original. |
| StringSentry | https://itch.io/t/6721593/stringsentry-for-godot-catch-broken-csvpo-handoffs-before-a-build | Commercial, closed source (USD 7.99; free 50-key demo) | Browser-local CSV/PO QA. | Not copied (no license to reuse). Confirms the handoff-QA need. |
| godot-infra (`godot-locale`) | https://github.com/coffeebeats/godot-infra | MIT | Python + uv + translate-toolkit (`pofilter`); PO/gettext focused; `{name}` brace check added 2026-11 (issue #692). | Not copied. External dependencies and PO focus differ from our stdlib-only CSV scope. |
| l10n-qa-validator | https://github.com/lorenzo-noceda/l10n-qa-validator | No license file | Generic `id,source_text,translated_text` CSV; Python 3.13 + uv. | Not copied (no license; not Godot's format). |
| LayerStringHelper | https://godotengine.org/asset-library/asset/4847 | MIT (asset library listing) | Godot 4.x runtime helper: set masks by layer-name arrays. | Not copied. Runtime convenience, not a static audit; confirms the bitmask pain point. |
| AnimationPlayer Refactor | https://godotengine.org/asset-library/asset/1777 and https://github.com/poohcom1/godot-animation-player-refactor | Asset listing says MIT; GitHub reports `NOASSERTION` (non-standard license file) | Godot 4 editor addon to rewrite track paths after renames. | Not copied (license unclear in-repo; interactive editor scope, not CI). |
| Animation Update Check | https://dh-game-tools.itch.io/animation-update-check | MIT (per devlog) | Godot 4.7.2-verified editor addon; reviews SpriteFrames vs AnimationPlayer frame tracks. | Not copied. Narrow SpriteFrames scope; our tool checks track node paths/properties/methods/names instead. |
| godot-pixel-collision | https://github.com/cubeww/godot-pixel-collision | See repo (C++ GDExtension) | Godot 4.5+ API, C++ build. | Out of scope (native build, runtime collision, not a dev check). |

### Official format references used (facts only, no text copied)

- Godot CSV translation format, UTF-8-without-BOM requirement, `_` comment
  columns, unique case-sensitive keys, `?plural`/`?context`/`?pluralrule`
  (4.6+), delimiter import option:
  https://docs.godotengine.org/en/stable/tutorials/i18n/localization_using_spreadsheets.html
  and https://docs.godotengine.org/en/stable/classes/class_resourceimportercsvtranslation.html
- Godot format-string specifiers (`%s %c %d %o %x %X %f %v`, modifiers
  `+ - . * digits`, `%%` escape) and `String.format()` `{name}`/`{0}`/`{}`
  placeholders:
  https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_format_string.html
- Collision layer/mask semantics (layer = what an object is, mask = what it
  scans; defaults 1/1; raycasts ignore areas unless `collide_with_areas`):
  https://docs.godotengine.org/en/stable/tutorials/physics/physics_introduction.html
  and community explanations (Godot Learning, 2026-11-26).
- AnimationPlayer track path failure modes (rename/move breaks paths silently;
  Godot 3→4 property renames such as `rect_position`→`position`):
  https://github.com/godotengine/godot/issues/72131 and
  https://bugnet.io/blog/fix-animationplayer-property-track-not-updating

Godot documentation is CC BY 3.0; only factual format specifications were used,
and no documentation text was copied into the tools.

## Rejected candidate ideas (and why)

- GDScript lint/style checker — well covered by `gdlint` (MIT) and Godot's own
  warnings; would duplicate mature tooling.
- Save-game binary variant decoder — unsafe/complex bounded decoding of
  `store_var` blobs; overlaps the repo's trust-gated `Compare-ManagedApi.ps1`
  philosophy and is too broad for a focused tool.
- UID reference auditor — substantially covered by `godot-uid-cache-auditor`.
- Tile atlas gutter checks — covered by `atlas-bleed-checker`.
- Export preset / Android settings checks — covered by
  `export-preset-integrity-linter`, `export-matrix`, and `export_doctor`.
- Runtime debug overlay addon (GDScript) — genuinely useful on-device, but could
  not be runtime-verified in this sandbox (no Godot binary); deferred rather than
  shipped unverified against the toolbox's own rules.

## Attribution

The three added commands (`translation-csv-auditor`, `collision-layer-auditor`,
`animation-track-auditor`) are original code under this repository's MIT license
(`LICENSE`). They reuse only in-repo shared helpers (`ai_tools/common.py`,
`ai_tools/godot_project.py`, `ai_tools/agent_reports.py`, and
`normalize_node_path` from `ai_tools/autoload_signal_graph_validator.py`). No
third-party code, assets, or notices are required.
