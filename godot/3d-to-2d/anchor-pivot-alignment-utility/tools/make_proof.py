#!/usr/bin/env python3
"""Render ``examples/alignment.png``: the same frames before and after alignment.

Left panel  - one frame per animation, overlaid the way an engine shows them
              with the raw sheets (canvas-centred). Four animations, four
              different ground lines: that is the hop/sink bug.
Right panel - the same frames after ``anchor-pivot bake``: one shared canvas,
              one shared pivot, every foot on the same row.

Both panels are lined up on the same output row, so the single pink line
running across the image is the ground the character should stand on.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from anchorpivot.image import RGBAImage  # noqa: E402
from anchorpivot.layout import LayoutOptions  # noqa: E402
from anchorpivot.pipeline import analyze  # noqa: E402
from anchorpivot.pngio import save_image  # noqa: E402
from anchorpivot.solver import SolveOptions  # noqa: E402
from anchorpivot.sources import discover  # noqa: E402

TINTS = {
    "hero_idle": (120, 220, 255),
    "hero_walk": (130, 255, 170),
    "hero_attack": (255, 170, 110),
    "hero_hurt": (255, 130, 195),
}
BG = (14, 17, 22, 255)
PANEL = (24, 30, 39, 255)
EDGE = (45, 54, 68, 255)
GROUND = (255, 77, 141, 255)
INK = (230, 237, 243, 255)
MUTED = (139, 153, 171, 255)
SCALE = 4
PAD = 10
GAP = 16
LABEL_H = 14

# A 3x5 pixel font - just the glyphs these two labels need.
FONT = {
    "A": ("010", "101", "111", "101", "101"),
    "B": ("110", "101", "110", "101", "110"),
    "E": ("111", "100", "110", "100", "111"),
    "F": ("111", "100", "110", "100", "100"),
    "O": ("111", "101", "101", "101", "111"),
    "R": ("110", "101", "110", "101", "101"),
    "T": ("111", "010", "010", "010", "010"),
    " ": ("000", "000", "000", "000", "000"),
}


def draw_text(img: RGBAImage, text: str, x: int, y: int, color, scale: int = 2) -> None:
    for i, ch in enumerate(text.upper()):
        glyph = FONT.get(ch)
        if not glyph:
            continue
        ox = x + i * 4 * scale
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    img.fill_rect(ox + gx * scale, y + gy * scale, scale, scale, color)


def silhouette(image: RGBAImage, color) -> RGBAImage:
    """Flatten a frame to a translucent silhouette in ``color``."""
    out = RGBAImage.new(image.width, image.height)
    r, g, b = color
    for y in range(image.height):
        for x in range(image.width):
            a = image.get_pixel(x, y)[3]
            if a >= 8:
                out.set_pixel(x, y, (r, g, b, 165 if a >= 128 else 70))
    return out


def scaled(image: RGBAImage, factor: int) -> RGBAImage:
    out = RGBAImage.new(image.width * factor, image.height * factor)
    for y in range(image.height):
        for x in range(image.width):
            px = image.get_pixel(x, y)
            if px[3]:
                out.fill_rect(x * factor, y * factor, factor, factor, px)
    return out


def main() -> int:
    raw = ROOT / "examples" / "raw"
    project = discover([str(raw)])
    result = analyze(
        project,
        solve_options=SolveOptions(reference_anim="hero_idle"),
        layout_options=LayoutOptions(pivot_at="content"),
    )

    # ------------------------------------------------- left: the raw sheets
    src_w = max(f.metrics.width for a in result.solution.animations for f in a.frames)
    src_h = max(f.metrics.height for a in result.solution.animations for f in a.frames)
    before = RGBAImage.new(src_w, src_h, PANEL)
    lines = []
    ref_row = 0
    for anim in result.solution.animations:
        frame = anim.frames[0]
        anim_input = project.animation(anim.name)
        ref = next(r for r in anim_input.frames if r.index == frame.index)
        image = ref.load(result.cache)
        dx, dy = (src_w - image.width) // 2, (src_h - image.height) // 2
        tint = TINTS.get(anim.name, (255, 255, 255))
        before.composite(silhouette(image, tint), dx, dy)
        row = int(round(frame.metrics.ground)) + dy
        lines.append((row, tint))
        if anim.name == "hero_idle":  # the sheet everything is aligned to
            ref_row = row

    # --------------------------------------------- right: after the rebake
    canvas = (result.layout.width, result.layout.height)
    after = RGBAImage.new(*canvas, PANEL)
    for anim_input in project.animations:
        anim = result.solution.animation(anim_input.name)
        frame = anim.frames[0]
        ref = next(r for r in anim_input.frames if r.index == frame.index)
        placement = result.layout.placement(anim_input.name, frame.index)
        cell = RGBAImage.new(*canvas)
        cell.paste(ref.load(result.cache), placement.dx, placement.dy)
        after.composite(silhouette(cell, TINTS.get(anim.name, (255, 255, 255))), 0, 0)
    pivot_row = int(round(result.layout.pivot[1]))

    left, right = scaled(before, SCALE), scaled(after, SCALE)
    for row, tint in lines:  # every ground line the raw art uses
        left.draw_hline(row * SCALE, 0, left.width - 1, (tint[0], tint[1], tint[2], 255))
    left.draw_hline(ref_row * SCALE, 0, left.width - 1, GROUND)
    right.draw_hline(pivot_row * SCALE, 0, right.width - 1, GROUND)

    # Line both panels up on their ground row so the fix is obvious.
    top_left = PAD + LABEL_H
    top_right = top_left + (ref_row - pivot_row) * SCALE
    height = max(top_left + left.height, top_right + right.height) + PAD
    width = PAD * 2 + GAP + left.width + right.width
    out = RGBAImage.new(width, height, BG)
    lx, rx = PAD, PAD + GAP + left.width
    out.composite(left, lx, top_left)
    out.composite(right, rx, top_right)
    out.draw_rect_outline(lx, top_left, left.width, left.height, EDGE)
    out.draw_rect_outline(rx, top_right, right.width, right.height, EDGE)
    shared = top_left + ref_row * SCALE
    for x in range(0, width, 6):  # dashed "this is the floor" line
        out.draw_hline(shared, x, min(x + 2, width - 1), (255, 77, 141, 120))
    draw_text(out, "BEFORE", lx, PAD, MUTED)
    draw_text(out, "AFTER", rx, PAD, INK)

    target = ROOT / "examples" / "alignment.png"
    save_image(target, out)
    print(f"wrote {target.relative_to(ROOT)} ({out.width}x{out.height})")
    print(f"  raw ground rows {sorted({row for row, _ in lines})} -> one pivot row {pivot_row}")
    print(f"  baked canvas {canvas[0]}x{canvas[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
