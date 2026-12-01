#!/usr/bin/env python3
"""Synthesise the example art shipped with the repository.

It fakes what a 3D-to-2D render pipeline usually spits out: anti-aliased
silhouettes with a soft contact shadow, plus the three classic defects this
utility exists to fix.

* ``idle``   - clean reference, feet planted on the floor
* ``walk``   - the whole sheet was rendered 3 px too high (character hovers)
               and the root motion was baked in (it drifts right)
* ``attack`` - a bigger canvas (the weapon needs room), rendered 2 px too low
               (character sinks), lunges forward, and one frame has an FX
               spark floating below the feet

Run ``python tools/make_examples.py`` to regenerate ``examples/raw``.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anchorpivot.image import RGBAImage
from anchorpivot.pngio import save_image

SS = 3  # supersampling for anti-aliased edges

SKIN = (226, 178, 138, 255)
ARMOR = (86, 120, 168, 255)
ARMOR_DARK = (58, 84, 124, 255)
CLOTH = (150, 72, 72, 255)
METAL = (196, 204, 214, 255)
SHADOW = (12, 16, 24, 110)
SPARK = (255, 214, 120, 235)


# ------------------------------------------------------------- rasterising
def _blend(img: RGBAImage, x: int, y: int, color, coverage: float) -> None:
    if coverage <= 0 or x < 0 or y < 0 or x >= img.width or y >= img.height:
        return
    a = color[3] * min(1.0, coverage)
    if a <= 0:
        return
    i = (y * img.width + x) * 4
    d = img.data
    sa = a / 255.0
    inv = 1.0 - sa
    d[i] = int(color[0] * sa + d[i] * inv + 0.5)
    d[i + 1] = int(color[1] * sa + d[i + 1] * inv + 0.5)
    d[i + 2] = int(color[2] * sa + d[i + 2] * inv + 0.5)
    d[i + 3] = min(255, int(a + d[i + 3] * inv + 0.5))


def _fill(img: RGBAImage, bounds, inside, color) -> None:
    x0, y0, x1, y1 = bounds
    x0 = max(0, int(math.floor(x0)))
    y0 = max(0, int(math.floor(y0)))
    x1 = min(img.width, int(math.ceil(x1)) + 1)
    y1 = min(img.height, int(math.ceil(y1)) + 1)
    step = 1.0 / SS
    base = step / 2.0
    weight = 1.0 / (SS * SS)
    for py in range(y0, y1):
        for px in range(x0, x1):
            cover = 0.0
            for sy in range(SS):
                yy = py + base + sy * step
                for sx in range(SS):
                    if inside(px + base + sx * step, yy):
                        cover += weight
            if cover > 0:
                _blend(img, px, py, color, cover)


def ellipse(img: RGBAImage, cx: float, cy: float, rx: float, ry: float, color) -> None:
    rx = max(0.01, rx)
    ry = max(0.01, ry)

    def inside(x: float, y: float) -> bool:
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0

    _fill(img, (cx - rx, cy - ry, cx + rx, cy + ry), inside, color)


def capsule(img: RGBAImage, x0: float, y0: float, x1: float, y1: float, r: float, color) -> None:
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1e-6

    def inside(x: float, y: float) -> bool:
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
        px, py = x0 + t * dx, y0 + t * dy
        return (x - px) ** 2 + (y - py) ** 2 <= r * r

    _fill(img, (min(x0, x1) - r, min(y0, y1) - r, max(x0, x1) + r, max(y0, y1) + r), inside, color)


# ------------------------------------------------------------------ poses
@dataclass
class Pose:
    bob: float = 0.0          # vertical body bob (pixels, up is negative)
    lean: float = 0.0         # torso lean
    leg_swing: float = 0.0    # +1 right leg forward
    arm_swing: float = 0.0
    weapon_angle: float = 0.0  # radians, 0 = pointing right
    weapon: bool = False
    crouch: float = 0.0


def draw_character(
    img: RGBAImage,
    feet_x: float,
    ground_y: float,
    pose: Pose,
    *,
    shadow: bool = True,
) -> None:
    """Draw a small humanoid standing with both feet on ``ground_y``."""
    hip_y = ground_y - 24 + pose.crouch + pose.bob
    shoulder_y = hip_y - 13
    head_y = shoulder_y - 7
    lean = pose.lean

    if shadow:
        ellipse(img, feet_x, ground_y - 1.0, 9.5, 2.6, SHADOW)

    # legs: feet stay on the floor, knees swing
    for side, swing in ((-1, pose.leg_swing), (1, -pose.leg_swing)):
        foot_x = feet_x + side * 2.6 + swing * 3.4
        knee_x = feet_x + side * 2.2 + swing * 2.0
        knee_y = (hip_y + ground_y) / 2.0 - abs(swing) * 1.2
        capsule(img, feet_x + side * 1.8, hip_y, knee_x, knee_y, 2.6, ARMOR_DARK)
        capsule(img, knee_x, knee_y, foot_x, ground_y - 1.4, 2.3, ARMOR_DARK)
        capsule(img, foot_x - 1.2, ground_y - 1.3, foot_x + 1.8, ground_y - 1.3, 1.3, (40, 46, 58, 255))

    # torso + head
    capsule(img, feet_x, hip_y, feet_x + lean, shoulder_y, 6.2, ARMOR)
    capsule(img, feet_x + lean * 0.6, hip_y + 1.0, feet_x + lean * 0.6, hip_y + 3.0, 5.6, CLOTH)
    ellipse(img, feet_x + lean * 1.2, head_y, 5.0, 5.4, SKIN)
    ellipse(img, feet_x + lean * 1.2, head_y - 2.4, 5.2, 3.0, ARMOR_DARK)

    # arms
    for side, swing in ((-1, -pose.arm_swing), (1, pose.arm_swing)):
        hand_x = feet_x + lean + side * 5.4 + swing * 3.2
        hand_y = shoulder_y + 9.5 - abs(swing) * 1.5
        capsule(img, feet_x + lean + side * 4.4, shoulder_y + 1.5, hand_x, hand_y, 2.1, ARMOR)
        if side == 1 and pose.weapon:
            angle = pose.weapon_angle
            tip_x = hand_x + math.cos(angle) * 17.0
            tip_y = hand_y + math.sin(angle) * 17.0
            capsule(img, hand_x, hand_y, tip_x, tip_y, 1.6, METAL)
            capsule(
                img,
                hand_x - math.sin(angle) * 3.0,
                hand_y + math.cos(angle) * 3.0,
                hand_x + math.sin(angle) * 3.0,
                hand_y - math.cos(angle) * 3.0,
                1.2,
                (120, 92, 56, 255),
            )


# ------------------------------------------------------------- animations
def make_idle(size=(64, 64), ground=58, frames=8):
    out = []
    for i in range(frames):
        phase = i / frames * math.tau
        img = RGBAImage.new(*size)
        pose = Pose(bob=math.sin(phase) * 0.9, lean=math.sin(phase) * 0.4, arm_swing=math.sin(phase) * 0.15)
        draw_character(img, size[0] / 2.0, ground, pose)
        out.append(img)
    return out


def make_walk(size=(64, 64), ground=55, frames=10, drift=0.8):
    """Rendered 3 px high (ground 55 instead of 58) with baked-in root motion."""
    out = []
    for i in range(frames):
        phase = i / frames * math.tau
        img = RGBAImage.new(*size)
        pose = Pose(
            bob=-abs(math.cos(phase)) * 1.8 + 0.9,
            lean=0.8,
            leg_swing=math.sin(phase) * 1.0,
            arm_swing=math.sin(phase) * 1.0,
        )
        draw_character(img, size[0] / 2.0 - (frames - 1) * drift / 2.0 + i * drift, ground, pose)
        out.append(img)
    return out


def make_attack(size=(80, 80), ground=70, frames=8):
    """Bigger canvas, sits 2 px low, lunges forward, one frame has stray FX."""
    out = []
    swing = [-2.4, -2.0, -1.2, -0.2, 0.7, 1.1, 0.9, 0.3]
    lunge = [0.0, -1.0, -1.5, 1.0, 4.5, 6.0, 4.0, 1.5]
    for i in range(frames):
        img = RGBAImage.new(*size)
        pose = Pose(
            bob=0.0 if i < 3 else -1.0,
            lean=1.2 + lunge[i] * 0.25,
            leg_swing=0.3 + lunge[i] * 0.12,
            arm_swing=0.2,
            weapon=True,
            weapon_angle=swing[i],
            crouch=1.2 if i in (1, 2) else 0.0,
        )
        draw_character(img, size[0] / 2.0 + lunge[i], ground, pose)
        if i == 5:  # a dust spark that floats below the feet
            ellipse(img, size[0] / 2.0 + 16, ground + 4, 2.2, 1.6, SPARK)
            ellipse(img, size[0] / 2.0 + 21, ground + 2, 1.3, 1.0, SPARK)
        out.append(img)
    return out


def pack_strip(frames) -> RGBAImage:
    if not frames:
        raise ValueError("no frames")
    w, h = frames[0].width, frames[0].height
    sheet = RGBAImage.new(w * len(frames), h)
    for i, frame in enumerate(frames):
        sheet.paste(frame, i * w, 0)
    return sheet


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    raw = root / "examples" / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    sheets = {
        "hero_idle": make_idle(),
        "hero_walk": make_walk(),
        "hero_attack": make_attack(),
    }
    for name, frames in sheets.items():
        path = raw / f"{name}.png"
        save_image(path, pack_strip(frames))
        print(f"wrote {path.relative_to(root)}  ({frames[0].width}x{frames[0].height} x {len(frames)})")

    # A folder of loose frames too, to exercise the other input style.
    loose = root / "examples" / "raw" / "hero_hurt"
    loose.mkdir(parents=True, exist_ok=True)
    for i in range(4):
        img = RGBAImage.new(64, 64)
        pose = Pose(bob=1.6 * i, lean=-1.2 - i * 0.8, leg_swing=-0.3, arm_swing=-0.6, crouch=i * 1.4)
        draw_character(img, 32.0 - i * 0.6, 59, pose)  # 1 px low
        save_image(loose / f"hurt_{i:02d}.png", img)
    print(f"wrote {loose.relative_to(root)}/hurt_*.png  (4 loose frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
