# 3D-to-2D Diff & Regressions Packer

Watches your `.blend` source files and compares newly baked 2D sprite sheets
against the previous build, highlighting **changed frames, cropping shifts,
or palette drift** *before* overwriting the assets your Godot scenes point to.

A bad re-bake (camera nudged, material recolored, sprite clipped by the frame
edge) no longer silently lands in your game: the candidate sits in staging,
gets graded frame-by-frame, and only a passing sheet is promoted over the
live asset — with the previous build backed up for rollback.

## Quick start

```bash
pip install -e .            # Pillow + numpy; nothing else required

packer demo                 # self-contained demo: two knight sheets, 3 planted regressions
packer init                 # scaffold packer.toml + folders in your project
packer watch                # watch .blend files -> bake -> diff -> report
packer pack                 # diff, then promote passing sheets over the Godot assets
packer serve                # dashboard with the latest report (http://localhost:8321)
```

Try the demo first — it generates a “previous” and a “candidate” sheet where
frame 2’s bounding box shifted, frame 5’s armor changed color, and frame 6
got shoved into the frame edge, then shows the FAIL report it produces:

```
❌ knight (demo): FAIL — 3 regression(s), 0 changed, 1 minor, 4 unchanged
   frame 2 [idle] REGRESSION: bounding box moved 8.5px (crop/anchor shift); content now touches the frame edge
   frame 5 [run]  REGRESSION: palette drift 34.3 (colors moved/vanished)
   frame 6 [run]  REGRESSION: 46% of pixels changed; bounding box resized by −12×+0px; likely cropped
```

## How it works

```
art/knight.blend ──watch──▶ blender bake ──▶ .packer/staging/knight.png (candidate)
                                                        │ diff vs previous build
              ┌─────────────────────────────────────────┴──────────────────────────┐
              ▼                                                                     ▼
     per-frame grading                                              PASS / WARN ──▶ promote
  pixels changed · RMSE · dHash                                     (backup old, copy new,
  bbox shift / resize / edge-clip                                    write .tres + manifest)
  palette drift · alpha coverage                                    FAIL ──▶ gate blocks,
                                                                     Godot asset untouched
```

**Per frame it measures**

| Signal | Catches |
|---|---|
| changed-pixel ratio, RMSE, perceptual hash | redraws, shading changes, wrong action baked |
| content bounding-box shift & resize | camera/anchor moved, scale changed, **cropping shift** |
| bbox touching the frame edge (new) | sprite **clipped** by the frame |
| empty ↔ non-empty flip | missing/blank frames, geometry that stopped rendering |
| dominant-palette drift (share-weighted) + appeared/vanished colors | **palette drift**, swapped materials, lighting changes |
| opaque-coverage (alpha) delta | silhouette growth/shrinkage |

Frames grade as `unchanged / minor / changed / regression`; the sheet verdict
is `PASS / WARN / FAIL`. All cut-offs live in `packer.toml [thresholds]`, so a
pixel-art project can demand near-identity while a painterly one loosens up.

## Commands

| Command | What it does |
|---|---|
| `packer init` | Write `packer.toml`, `.packer/staging/`, `art/`, `game/sprites/`, Godot stub |
| `packer demo [--out DIR]` | Generate demo sheets + JSON/HTML report (exit 2 on FAIL) |
| `packer check --candidate N.png --baseline O.png` | Diff two sheets; no config needed (`--frame-width/--columns` for geometry) |
| `packer bake art/hero.blend` | Run Blender headless (`blender/bake_sprites.py`), tile frames into the staging sheet |
| `packer pack-frames FRAMES_DIR --out sheet.png` | Tile a folder of PNG frames into a sheet (Blender-free bake path) |
| `packer pack [--asset NAME] [--force]` | Diff every asset; promote the passing ones, back up the old builds |
| `packer watch [--promote] [--no-bake]` | Poll `.blend` + staged candidates (debounced); re-bake and re-diff on change |
| `packer serve [--port 8321] [--state-dir DIR]` | Serve the HTML report + `/api/report` + `/api/recheck` |
| `packer rollback knight` | Restore the newest backup over the live asset |

Exit codes: `0` pass/promoted, `2` verdict FAIL (gate blocked), `1` usage/IO errors —
so `packer pack` drops straight into CI as a regression gate for art changes.

## Godot output

Promotion writes, next to the promoted PNG:

- **`<name>.spriteframes.tres`** — Godot 4 `SpriteFrames` with one
  `AtlasTexture` per frame and one animation per configured row; point an
  `AnimatedSprite2D` at it (`res://sprites/knight.spriteframes.tres`).
  See `examples/godot/knight_scene_example.gd`.
- **`<name>.manifest.json`** — sheet size, frame regions, animations, SHA-256
  and verdict; the machine-readable contract for tools/tests.
- **`.packer/backups/<asset>/<timestamp>_<file>`** — previous build, restored
  by `packer rollback`.

## Configuration (`packer.toml`)

See `examples/packer.toml` for the full annotated file. Sheets are described
by frame size + column count; animations are rows (or explicit start frames);
each `[[assets]]` entry ties a `.blend`, its staged candidate, and the live
Godot-facing target together:

```toml
[[assets]]
name = "knight"
blend = "art/knight.blend"
candidate = ".packer/staging/knight.png"   # freshly baked, untrusted
target = "game/sprites/knight.png"         # what your scenes point to
godot_res = "res://sprites/knight.png"
```

## Reports

Every check writes `.packer/report.json` (full metrics per frame) and
`.packer/report.html` — a self-contained page (thumbnails inlined) showing
previous vs candidate vs diff-heatmap per frame, bbox overlays, palette
swatches old → new, and the reason each frame was flagged. `packer serve`
hosts the latest one.

## Notes & limits

- Baking needs Blender on PATH (or `[bake] blender = "..."`); without it you
  get a clear error, and `check` / `pack-frames` still work on any PNGs.
- `blender/bake_sprites.py` renders every scene frame from N turntable
  directions to transparent PNGs; tiling happens in the packer (Blender’s
  Python has no Pillow).
- The watcher is polling-based (no required deps) with settle debounce, so
  Blender’s bursty `.blend` writes trigger exactly one pipeline run.

## Development

```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest     # 9 tests: diff engine, gate, rollback, tiling…
```

MIT licensed.
