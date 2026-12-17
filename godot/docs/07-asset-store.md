# 07 — The Asset Store (and the Asset Library it replaced)

## Where addons come from now

- The **Godot Asset Store** (store.godotengine.org) is the current
  distribution channel: announced on the official blog as
  live/stable (beta began May 2026) and **integrated into the
  Godot 4.7 editor**. (The docs' Asset Store page still says
  "currently in beta" — the blog is the more recent statement;
  noted here so the discrepancy doesn't confuse.)
- The old **Asset Library** is **deprecated** and being set
  read-only. Assets were **not auto-migrated** — authors had to
  re-upload to the Store — so a missing or stale Store listing for
  a known addon usually means the author hasn't moved it yet; the
  project's GitHub releases are the fallback source.

## How an install lands in a project

Whichever storefront you use, the mechanics are the same:

1. The download lands in the project's **`addons/`** folder.
2. Editor plugins are enabled under **Project Settings →
   Plugins**.
3. Android plugins additionally need enabling in the Android
   export preset, and a Gradle build (docs/03, docs/06).
4. The addon becomes part of the project tree — commit it like
   any other source (docs/02), and record its version in the
   project docs, because storefronts do not pin versions for you.

## Choosing addons

- Prefer addons whose repo shows releases matching your engine
  version; an addon built for 4.2-era APIs may load in 4.7 and
  still misbehave.
- Check the license before bundling anything into a shipped game,
  and keep third-party code inside `addons/` — never copied into
  your own folders, where its origin gets lost.

## Shared Asset Discovery References

For GitHub tools and add-ons, see the [Godot tools catalog](../reference/github-godot-tools.md). Use it when the built-in engine and local asset library do not cover the job.

For Sean's local game projects, start with the canonical shared index at
`<user-profile>/Repo/GodotAssets/ASSET-REFERENCES.md`. It records selected
local archive inspections, provenance gaps and external discovery sources. Keep
the asset inventory there rather than copying it into each game or this guide.
That machine-local library is not bundled with DevTools; a missing local path
does not authorize an automatic download or installation.

The following pinned references were requested for game projects. Their primary
license files were read on 2026-11-28; no referenced asset/addon was imported,
executed or qualified for Godot 4.7.2, a renderer, Windows or Android.

| Pinned Reference | Discovery Scope | License Evidence And Limit |
| --- | --- | --- |
| [TMHSDigital/Free-Game-Dev-Assets](https://github.com/TMHSDigital/Free-Game-Dev-Assets/tree/12fddaaf97320c8df4c374785dbe135ecf9beba9) | Link catalog for asset/tool sources | [CC0-1.0 catalog license](https://github.com/TMHSDigital/Free-Game-Dev-Assets/blob/12fddaaf97320c8df4c374785dbe135ecf9beba9/LICENSE); linked assets retain their own terms. This is not a local asset payload. |
| [pigdevstudio/assets](https://github.com/pigdevstudio/assets/tree/65228c9234b16ae842597b239a6f284ad7ce6a4a) | Godot audio, controller and game-feel kits | [Root UNLICENSE](https://github.com/pigdevstudio/assets/blob/65228c9234b16ae842597b239a6f284ad7ce6a4a/UNLICENSE); inspect each selected kit's files, notes and engine API before reuse. |
| [zuujis-cc0/free-game-assets](https://github.com/zuujis-cc0/free-game-assets/tree/cf564e1dc89b15fcaf9e04a4e01d74d8d0909b5d) | Discovery hub for 3D/2D art, backgrounds, icons and effects | [Root CC0-1.0 declaration](https://github.com/zuujis-cc0/free-game-assets/blob/cf564e1dc89b15fcaf9e04a4e01d74d8d0909b5d/LICENSE); verify the particular linked pack/file and applicable source terms. |

Before adoption, retain the exact selected file hash, original source and revision,
applicable license/attribution, import settings and actual runtime evidence in the
consuming project's provenance record. A repository name, license string or
catalog entry does not establish trust, compatibility or permission for every
linked file. These reference-only links add no runtime dependencies.

## Separate Asset Data, Authoring Tools And Runtime Plugins

Observed on 2026-12-03 while preparing a Godot 4.7.2 Android prototype. The
canonical inventory remains in the external GodotAssets library; these are
selection lessons, not a second asset catalog.

- A catalog can lag newly added ZIPs. Read a bounded ZIP member list and the
  selected member's source/license notices as data before choosing an import.
  Do not run bundled editors, scripts or plugins merely to inspect art.
- The local `Effekseer x64.zip` contained 875 members under
  `Effekseer1.80.8Win/`: a Windows authoring distribution, with no member path
  containing `Godot`, ending in `.gdextension`, or ending in `.so` in the
  inspected inventory. Its presence does not supply an Android runtime plugin.
  `Sample/readme.txt` declares the bundled sample effects CC0 and requests
  optional Effekseer/contributor credit. `Sample/00_Basic/Texture/Burst01.png`
  and `Cloud01.png` are candidates for a native Godot particle material after
  visual/import checks; that is separate from playing authored Effekseer effects.
- [EffekseerForGodot4](https://github.com/effekseer/EffekseerForGodot4) is the
  separate upstream runtime integration. Its README describes native Android
  builds using SCons and an Android NDK on macOS/Linux. The README was read;
  no plugin was installed, built or run, and Godot 4.7.2/Mobile/Android
  compatibility, exported dependencies and performance remain untested.
- Small data-only candidates were also identified: a 1K Aarfontein Dawn 2 HDR
  with Dario Barresi/Poly Haven source credit and CC0 notice, plus selected
  Kenney Factory Kit GLBs and Sci-Fi Sounds OGGs with their bundled CC0 notices.
  Retain the selected notices and hashes in the consuming game. Discovery and
  license-text inspection do not establish final import/render/audio behavior.
- A GLB need not be self-contained: the selected Factory Kit models referenced
  `Textures/colormap.png`. Copying only the GLBs produced white surfaces;
  retaining that relative texture dependency restored their palette.
- The selected Effekseer Burst01/Cloud01 PNGs were RGB without alpha. Default
  Sprite3D rendering showed dark quads; a native additive StandardMaterial3D
  removed the black backdrop in the reviewed desktop captures.
- An HDR sky can be imported yet visually hidden by fog. In this case,
  `fog_sky_affect=1` obscured it; reducing sky fog influence exposed the HDR.

Evidence: PowerShell 7 `System.IO.Compression.ZipFile.OpenRead` member/notice
reads and the local catalog search returned exit 0. No authoring editor was
launched during this inspection. A subsequent Godot 4.7.2 `ed1daf0bf` desktop
render check reported 104 geometry assertions, 10 runtime assertions, zero
errors and eight captures in
`runs/20261204T012033234Z-cbe82eb0ffe4405b9d43483c9e8ef02e/`.
Those desktop observations do not establish native Android behavior or device
performance; both remain unperformed.
## Local Verified Asset Pack (DevTools)

Unlike the link-only discovery references above, DevTools bundles a small curated
pack of **verified local payloads** in [`godot/assets/`](../assets/README.md):
226 free Godot game assets (3D models, skeletal animations, 2D sprites, tilesets,
textures, VFX and audio) from the official Kenney Starter Kits (**CC0-1.0**) and
`godotengine/godot-demo-projects` (**MIT**). Each file is pinned to an upstream
commit and SHA-256, with its license and attribution recorded in
[`ASSET_SOURCES.md`](../assets/ASSET_SOURCES.md) and a hash inventory in
[`manifest.json`](../assets/manifest.json). Every pack keeps its upstream `LICENSE`.

This pack is data only — no executable/project code, and nothing was imported or
run in Godot. It does not replace the machine-local `GodotAssets` library above;
it is a repo-bundled, redistribution-verified subset for prototyping. Candidates
whose terms could not be verified for redistribution (Quaternius' QAL packs, brand
logos, OFL fonts, third-party music) were excluded with reasons in the ledger.
Verify offline with
`python -m unittest discover -s development/tests -p test_game_assets.py -v`.
