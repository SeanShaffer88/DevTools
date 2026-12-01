"""Procedural demo sheets: a little knight, baked twice.

The second bake deliberately contains the three regressions this tool
exists to catch, so `packer demo` always shows a meaningful FAIL report:

  frame 2 — bounding box shifted +9px (camera/anchor moved)
  frame 5 — palette drift (armor recolored blue -> red)
  frame 6 — sprite pushed into the frame edge (cropped)
  frame 1 — tiny sub-threshold shading change (should stay minor/clean)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

FW = FH = 64
COLS, ROWS = 4, 2


def _knight(draw: ImageDraw.ImageDraw, cx: int, cy: int, armor, bob: int = 0,
            sword_up: bool = False):
    cy += bob
    # legs, body, head, plume, sword, shield
    draw.rectangle([cx - 10, cy + 12, cx - 3, cy + 22], fill=(60, 55, 70, 255))
    draw.rectangle([cx + 3, cy + 12, cx + 10, cy + 22], fill=(60, 55, 70, 255))
    draw.rectangle([cx - 12, cy - 8, cx + 12, cy + 13], fill=armor + (255,))
    draw.rectangle([cx - 12, cy - 8, cx + 12, cy - 2], fill=(255, 255, 255, 60))
    draw.ellipse([cx - 9, cy - 24, cx + 9, cy - 7], fill=(232, 190, 150, 255))
    draw.rectangle([cx - 9, cy - 24, cx + 9, cy - 17], fill=(150, 155, 170, 255))
    draw.line([cx, cy - 24, cx + 4, cy - 32], fill=(200, 60, 60, 255), width=3)
    if sword_up:
        draw.line([cx + 14, cy + 4, cx + 24, cy - 14], fill=(210, 215, 225, 255), width=3)
    else:
        draw.line([cx + 14, cy + 4, cx + 22, cy + 12], fill=(210, 215, 225, 255), width=3)
    draw.ellipse([cx - 22, cy - 4, cx - 12, cy + 12], fill=(120, 90, 40, 255))


def make_sheet(path, variant: str = "old") -> Path:
    sheet = Image.new("RGBA", (FW * COLS, FH * ROWS), (0, 0, 0, 0))
    armor_old, armor_new = (70, 110, 190), (205, 60, 55)
    for i in range(COLS * ROWS):
        frame = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        d = ImageDraw.Draw(frame)
        cx, cy, bob = 32, 34, (0, -2, 0, 2)[i % 4]
        armor = armor_old
        if variant == "new":
            if i == 1:
                d.rectangle([20, 20, 26, 26], fill=(255, 255, 255, 18))  # faint shading
            if i == 2:
                cx += 9                                    # bbox / anchor shift
            if i == 5:
                armor = armor_new                          # palette drift
            if i == 6:
                cx = 10                                    # shoved into the edge: cropped
        _knight(d, cx, cy, armor, bob=bob, sword_up=(i >= 4))
        r, c = divmod(i, COLS)
        sheet.paste(frame, (c * FW, r * FH), frame)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path


def make_demo(out_dir) -> dict:
    out = Path(out_dir)
    old = make_sheet(out / "knight_previous.png", "old")
    new = make_sheet(out / "knight_candidate.png", "new")
    return {"baseline": old, "candidate": new}
