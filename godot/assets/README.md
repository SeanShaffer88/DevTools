# Free Godot Game Assets

A curated, **100% free** library of Godot-ready game assets: 3D models, skeletal
animations, 2D sprites, tilesets, textures, VFX textures/meshes and audio. Every
file is an exact upstream copy under a permissive license (**CC0-1.0** or **MIT**),
pinned to a source commit and SHA-256. No executable code, installers or Godot
project files are included, and nothing here was run or imported into an engine.

- **Provenance and licenses:** [ASSET_SOURCES.md](ASSET_SOURCES.md) — each asset's
  original source, license and attribution.
- **Cryptographic inventory:** [manifest.json](manifest.json) — path, category,
  size and SHA-256 for all 226 files.
- **Payloads:** [vendor/](vendor/) — one folder per source pack, each keeping its
  upstream `LICENSE` and `SOURCE-README.md` (the license evidence).

## What's inside

| Category | Files | Examples |
| --- | --- | --- |
| 3D models | 66 | Vehicles, track/road pieces, buildings, platforms, arena walls, weapons |
| Animations | 2 | `character-soldier.glb` (32 clips), `character.glb` (4 clips) |
| Tilesets | 28 | 2D platformer tiles, isometric dungeon tiles, 26 hexagon terrain tiles |
| Sprites | 55 | Match-3 gems/cursors, pixel robot/enemy/props, crosshairs, decorations |
| Textures | 5 | Kenney colormap atlases (shared by each kit's models) |
| VFX | 15 | Smoke/sparkle/particle sprites, explosion flipbook, dust/brick meshes |
| Audio | 35 | Engine/skid/impact, jump/coin/land, blaster/enemy, UI and ambience loops |

Packs: `kenney-racing`, `kenney-match3`, `kenney-platformer`, `kenney-city`,
`kenney-arena` (Mini Arena), `kenney-fps`, and four `godot-demo-*` packs
(platformer, isometric, hex, particles).

## Licensing (read before shipping)

- **Kenney Starter Kits** — repository MIT; the 2D sprites, 3D models and sound
  effects are **CC0-1.0** (public domain), stated verbatim in each pack's
  `SOURCE-README.md`. Free for commercial use, no attribution required,
  redistribution allowed. Courtesy credits (e.g. the Racing skid sound by
  Landeplage) are preserved in [ASSET_SOURCES.md](ASSET_SOURCES.md).
- **Godot Demo Projects** — **MIT** (Godot Engine contributors). Keep the MIT
  notice (each pack's `LICENSE`) when redistributing.

When you copy assets into a game, carry the applicable `LICENSE` and, for MIT
packs, the copyright notice. CC0 packs need no notice but keeping `SOURCE-README.md`
is good provenance. Excluded candidates (Quaternius' redistribution-restricted QAL
packs, brand logos, OFL fonts, oversized skyboxes, third-party music) are listed
with reasons in [ASSET_SOURCES.md](ASSET_SOURCES.md).

## Using these in Godot 4

These are plain data files (`.glb`, `.png`, `.webp`, `.ogg`, `.wav`); copy the ones
you need into your project and let Godot import them. They are **not** a runnable
project and contain no `.tscn`/`.gd`/`project.godot`.

1. Copy a pack (or selected files) from `vendor/<pack>/` into your project, e.g.
   `res://assets/<pack>/`. Keep the `LICENSE` alongside MIT-licensed files.
2. **3D models:** import `.glb` scenes; the animated characters expose clips
   (idle/walk/jump, etc.) via an `AnimationPlayer` after import. Colormap atlases
   in `models/Textures/` are referenced by the kit's models.
3. **2D sprites/tilesets:** for tilesets (`tiles.webp`, `isotiles.png`,
   `WWT-*.png`) create a `TileSet` and slice the atlas in the editor; region sizes
   are not baked into these files. Set filter mode to match your pixel-art style.
4. **Textures/data maps:** select the correct import preset; colormap atlases are
   sRGB color textures.
5. **Audio:** `.ogg`/`.wav` import as `AudioStream`; audition before shipping.

Import settings, collision shapes, LODs and renderer/target compatibility are
**not** configured here. The verified toolbox engine is Godot 4.3; these assets
were not imported or runtime-tested in any engine version, so treat a successful
import as a starting point, not a certification.

## Verify offline

Python 3.10+ standard library, no network, no asset execution:

```text
python -m unittest discover -s development/tests -p test_game_assets.py -v
```

The test re-hashes every vendored file against `manifest.json`, confirms each pack
carries a `LICENSE`, and rejects unlisted or oversized files.

## Provenance and limits

Acquired 2026-12-03 from the official `KenneyNL` GitHub starter kits and
`godotengine/godot-demo-projects`, pinned to exact commits (see
[ASSET_SOURCES.md](ASSET_SOURCES.md)). License terms were read from each original
source. Files were downloaded as data and validated by format signature only —
no archive was executed, no project imported, no engine run. Visual quality,
audio audition, animation retargeting, collision physics and per-version engine
compatibility remain unverified. This pack is third-party art/audio, distinct from
the original procedural media in
[development/starter-assets/](../../development/starter-assets/README.md), and
complements the link-only discovery references in
[godot/docs/07-asset-store.md](../docs/07-asset-store.md).
