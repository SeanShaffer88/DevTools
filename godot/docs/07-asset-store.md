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

For Sean's local game projects, start with the canonical shared index at
`C:/Users/Sean Shaffer/Repo/GodotAssets/ASSET-REFERENCES.md`. It records selected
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
