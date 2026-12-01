# Anchor & Pivot Alignment Utility

**Stop your character from hopping, sinking and sliding when it switches animations.**

When 2D sprites are rendered out of a 3D scene (Blender, Maya, Unity, a turntable script…),
every animation comes back on its own canvas with its own framing. The idle sheet sits two
pixels higher than the walk sheet, the attack sheet was rendered on a bigger canvas to fit the
weapon, and one hurt frame drifted sideways. In‑engine the feet never line up: the character
pops up and down and slides left and right whenever the animation changes.

`anchor-pivot` measures the silhouette of **every frame**, works out where the feet / ground /
centre actually are, and then makes all of the sheets agree on **one pivot** — either by
emitting per‑frame offsets for Godot, or by baking corrected PNGs.

![Four animations overlaid: four different ground lines before, one shared ground line after](examples/alignment.png)

*One frame from each of the four example animations, overlaid. Left: as the raw sheets come
out of the renderer — four ground lines up to 7 px apart. Right: after `anchor-pivot bake` —
one canvas, one pivot, one floor. (`python tools/make_proof.py` regenerates it.)*

```
$ anchor-pivot inspect examples/raw --reference hero_idle

  animation     n  frame  groundΔ     xΔ   hop  drift  policy x/y              shift  contact
  ───────────  ──  ─────  ───────  ─────  ────  ─────  ────────────────  ───────────  ───────
  hero_attack   8  80x80    +4.00  +0.87  0.00   6.05  preserve/flatten  -0.87,-4.00        7
  hero_hurt     4  64x64    +1.00  -1.00  0.00   1.83  flatten/flatten   +1.00,-1.00        4
  hero_idle     8  64x64    +0.00  +0.00  0.00   0.00  flatten/flatten   +0.00,+0.00        8
  hero_walk    10  64x64    -3.00  -0.15  0.00   7.11  preserve/flatten  +0.15,+3.00       10

  sheets agree on the ground line: 7.00 px apart  →  0.00 px after alignment
  horizontal anchors differ by 1.87 px before alignment
  output canvas 40x57, pivot at (13.0717, 52) · use Sprite2D.offset = -pivot
```

* **Zero dependencies.** Pure Python ≥ 3.9, including the PNG codec. Pillow is used
  automatically if it happens to be installed, but nothing requires it.
* **Non‑destructive by default.** `inspect`, `align` and `doctor` never touch a pixel.
* **Godot 4 native output.** `SpriteFrames` `.tres` (`format=3`) with `AtlasTexture`
  sub‑resources, a typed `*_pivots.gd` constants file, a JSON manifest, an optional editor
  addon, and a self‑contained HTML report.

---

## Install

```bash
git clone https://github.com/SeanShaffer88/Anchor-Pivot-Alignment-Utility
cd Anchor-Pivot-Alignment-Utility
pip install -e .            # provides the `anchor-pivot` command
# optional, faster PNG IO:
pip install -e ".[fast]"
```

No install needed either — the repo runs as a module:

```bash
python -m anchorpivot inspect path/to/sheets
```

## 60‑second tour

The repo ships a deliberately broken example character (`examples/raw`, regenerate with
`python tools/make_examples.py`): idle is clean, **walk floats 3 px**, **attack sinks 4 px** on
a bigger canvas and carries a stray FX spark, **hurt** is a folder of loose frames 1 px low.

```bash
# 1. what is wrong?
anchor-pivot inspect examples/raw --reference hero_idle

# 2. interactive, zoomable report (frame overlays, ground lines, pivots)
anchor-pivot report examples/raw -o build/

# 3a. fix it without touching the art: offsets for Godot
anchor-pivot align examples/raw -o build/

# 3b. …or bake corrected sheets that just work anywhere
anchor-pivot bake examples/raw -o build/ --reference hero_idle --res-root res://art/hero

# 4. keep it fixed (exit code 1 when a sheet drifts again)
anchor-pivot doctor examples/raw --fail-on warn
```

After `bake`, re‑measuring the output shows the job is done — the four sheets now share one
ground line and one canvas, and `doctor` is happy:

```
$ anchor-pivot doctor build/sheets
  sheets agree on the ground line: 0.00 px apart  →  0.00 px after alignment
  verdict: PASS
```

## How it works

1. **Measure** (`measure.py`, `mask.py`) — each frame is reduced to two masks: *content*
   (`alpha ≥ --alpha-threshold`, includes FX, AA and soft shadows) and *body*
   (`alpha ≥ --solid-threshold`). The ground line, foot band, bounding boxes, centroid,
   blob count and edge contacts come from those. A soft contact shadow therefore never
   drags the feet down, and a weapon trail never pulls the pivot sideways.
2. **Anchor** (`anchors.py`) — a continuous (sub‑pixel) anchor per frame: `feet` (default,
   weighted centre of the foot band on the ground line), `bottom-center`, `bbox-center`,
   `mass-center`, `top-center`, `canvas-center` or `fixed`.
3. **Solve** (`solver.py`) — everything is expressed **relative to each frame's centre**, so
   sheets with different canvas sizes can be compared directly. Per animation a robust
   estimate is taken (`contact` level by default: the deepest cluster of frames that actually
   touch the floor, so a jump's airborne frames don't lift the ground line). One animation
   becomes canonical (`--reference`, `--canonical`, otherwise the frame‑count‑weighted
   median) and the rest are shifted onto it. Per axis the policy is chosen automatically:
   *flatten* (pin every frame) when the wobble is below `--jitter PX`, *preserve* (shift the
   whole sheet, keep the motion) when the movement is real — so a lunge or root motion
   survives while render jitter is removed.
4. **Lay out** (`layout.py`) — one shared output canvas and one pivot, with optional
   sub‑pixel fitting that picks the whole‑pixel paste position minimising residual error.
5. **Emit** (`exporters/`) — manifest, `.tres`, `.gd`, HTML, addon — and optionally
   **bake** (`bake.py`) re‑centred frames and sheets.

## Commands

| Command | What it does | Writes |
| --- | --- | --- |
| `inspect` | Measure and explain every misalignment. `--frames-table` for per‑frame numbers. | nothing |
| `align` | Solve pivots, emit offsets/manifest/`.tres`/`.gd`/HTML. | no pixels |
| `bake` | Re‑centre the pixels: normalised frames and/or packed sheets, plus all exports. | PNGs + exports |
| `doctor` | CI gate. Exit 1 when sheets disagree (`--fail-on warn\|error\|never`, `--strict`). | nothing |
| `report` | Self‑contained HTML inspector (frames embedded as data URIs). | one `.html` |
| `init` | Starter `anchorpivot.toml`, optionally the Godot addon (`--godot-addon DIR`). | config |

Every command takes the same inputs and tuning flags; `anchor-pivot <cmd> --help` lists them.

### Inputs

Point it at anything:

```bash
anchor-pivot inspect art/hero                    # folder: sheets, sub-folders and loose frames
anchor-pivot inspect idle.png walk.png           # individual sheets
anchor-pivot inspect --anim swing=fx/swing.png   # name an animation explicitly
anchor-pivot inspect sheets/ --frame-size 64x64  # force the cell size
anchor-pivot inspect sheets/ --grid 4x2          # …or the grid shape
anchor-pivot inspect -c anchorpivot.toml         # a project file
```

Sprite sheets are sliced automatically: cell size is taken from a frame count, a square
canvas, a strip of square cells, or a structural scan of both axes that only accepts a split
when no art crosses a cell boundary and each cell holds exactly one island. If a sheet is
genuinely ambiguous (solid art packed edge to edge) the tool **says so and stops** instead of
guessing — pass `--frame-size`, `--grid` or `--frames`. Sheets baked by this tool carry a
hidden `.anchorpivot.json` index next to them, so baked output always reads back exactly.

Loose frames are grouped with `--pattern` (default `^(?P<anim>.*?)[ _\-.]*(?P<index>\d+)$`),
and frames are ordered naturally (`f2.png` before `f10.png`).

### Useful flags

```
--anchor feet|bottom-center|bbox-center|mass-center|top-center|canvas-center|fixed
--reference ANIM          align everything to this sheet (usually idle)
--axes xy|x|y|none        correct both axes, one, or neither
--mode auto|rigid|per-frame
--jitter PX               wobble below this is render error, above it is animation
--remove-root-motion      pin a walk cycle that travels across its sheet
--flatten-outliers        pin odd frames individually instead of holding them
--largest-blob            ignore FX / dust / weapon trails when measuring
--min-blob-area PX        …or drop blobs smaller than N pixels
--solid-threshold 128     alpha below this is "soft" (contact shadows, AA)
--canvas auto|source|WxH  output canvas; --padding PX; --even-canvas
--pivot-at content|center pivot at the art (tight) or at the canvas centre (zero config)
--emit json,tres,gd,html,addon,frames,sheets,all,none
--sheet strip|grid|column|none   (bake) output packing, with --columns N
--dry-run                 (bake) compute and list everything, write nothing
--json                    machine-readable manifest on stdout
```

## Using the result in Godot 4

### A. Baked sheets — nothing to configure

```bash
anchor-pivot bake art/hero -o build/ --reference idle --res-root res://art/hero
```

Copy `build/sheets/*.png` into the project and use `build/<project>_frames.tres` as the
`SpriteFrames` of a plain `AnimatedSprite2D`. Every animation shares one canvas and one
pivot, so with `centered = true` the only thing left is to put the pivot on the node origin:

```gdscript
# generated constants, build/hero_pivots.gd
sprite.centered = true
sprite.offset = HeroPivots.OFFSET_CENTERED   # Vector2(6.9283, -23.5)
# or simply bake with --pivot-at center, and offset stays (0, 0)
```

### B. Original art, offsets only

```bash
anchor-pivot align art/hero -o build/ --emit json,gd,tres,addon
```

The pixels are untouched; the correction lives in the node offset.

```gdscript
# 1. generated constants (no file IO):
func _ready() -> void:
    sprite.frame_changed.connect(func(): HeroPivots.apply(sprite))

# 2. or the addon node: swap AnimatedSprite2D for AnchorPivotSprite2D and set
#    manifest_path = "res://build/hero_pivots.json"
```

### C. `.tres` only, no runtime code

`--tres-mode margin` writes `AtlasTexture` sub‑resources whose `region` is the tight art and
whose `margin` re‑pads every frame back to the one shared canvas — the alignment is carried
by the resource itself:

```tres
[sub_resource type="AtlasTexture" id="AtlasTexture_walk_000"]
atlas = ExtResource("1_walk")
region = Rect2(72, 9, 21, 48)
margin = Rect2(6, 4, 19, 9)
```

## Project file

`anchor-pivot init .` writes a commented `anchorpivot.toml` (JSON is accepted too — and is
the portable choice: reading TOML needs Python 3.11+, or `pip install anchor-pivot[toml]`):

```toml
name = "hero"
root = "."
fps = 12

[settings]
anchor = "feet"
reference_anim = "idle"
jitter_tolerance = 2.0
pivot_at = "content"

[[animation]]
name = "idle"
sheet = "raw/idle.png"
frame_size = [64, 64]

[[animation]]
name = "attack"
frames = "raw/attack"      # a folder of loose frames works too
loop = false
motion_y = "preserve"      # keep the lunge; only align the sheet as a whole
```

## Continuous integration

`doctor` is the gate — it re‑measures the art and fails the build when a new export drifts:

```yaml
- run: pip install anchor-pivot
- run: anchor-pivot doctor art/hero --fail-on warn
```

Exit codes: `0` clean · `1` issues at or above `--fail-on` · `2` bad input/usage · `130` interrupted.

## Library API

```python
from anchorpivot import analyze, discover, bake

project = discover(["art/hero"])
result = analyze(project)                      # metrics + solution + layout + issues
print(result.solution.cross["ground_spread_before"])
bake(project, result.solution, result.layout, "build/", cache=result.cache)
```

`measure_frame`, `solve`, `plan_layout`, `build_issues`, `exit_code`, `load_image`,
`save_image` and the `RGBAImage` type are all exported from the package root.

## The output files

| File | Contents |
| --- | --- |
| `<project>_pivots.json` | Full manifest: options, per‑frame metrics, anchors, offsets, placements, issues, layout, bake map. `format: "anchor-pivot/1"`. |
| `<project>_pivots.gd` | Typed Godot constants: `CANVAS`, `PIVOT`, `OFFSET_CENTERED`, `FPS`, `SPRITE_OFFSETS` + `apply()`. |
| `<project>_frames.tres` | Godot 4 `SpriteFrames` with one `AtlasTexture` per frame (baked cells or re‑padded margins). |
| `<project>_report.html` | Standalone inspector: every frame with its silhouette, ground line and pivot. |
| `sheets/*.png`, `frames/**` | Baked art (`bake` only), plus the hidden `.anchorpivot.json` cell index. |
| `addons/anchor_pivot/` | `AnchorPivotSprite2D` runtime helper + editor plugin. |

## Development

```bash
python -m unittest discover -s tests -t tests    # 78 tests, no dependencies
python tools/make_examples.py                    # regenerate examples/raw
```

The test suite covers the PNG codec against golden fixtures (gray, palette+tRNS, RGB,
gray+alpha, interlaced), silhouette measurement, the statistics and solver, layout and baking
(including a bake → re‑measure idempotency check), every exporter, and the CLI end to end.

## License

MIT — see [LICENSE](LICENSE).
