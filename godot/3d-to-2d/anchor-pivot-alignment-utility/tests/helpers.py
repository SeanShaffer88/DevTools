"""Shared fixtures: tiny synthetic characters with exactly known geometry."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anchorpivot.image import RGBAImage
from anchorpivot.pngio import save_image
from anchorpivot.sources import AnimationInput, FrameRef, Project

BODY = (200, 60, 60, 255)
SOFT = (0, 0, 0, 60)  # a contact shadow: visible, but not "body"


def make_frame(
    size: Tuple[int, int] = (32, 32),
    *,
    ground: int = 24,
    center_x: float = 16.0,
    width: int = 6,
    height: int = 14,
    shadow: bool = False,
    shadow_depth: int = 2,
    speck: Optional[Tuple[int, int]] = None,
) -> RGBAImage:
    """A rectangular 'character' standing with its feet on ``ground``.

    ``ground`` is the first row *below* the body, so ``metrics.ground`` (the
    continuous bottom edge of the body) comes out exactly equal to it.
    """
    img = RGBAImage.new(*size)
    x0 = int(round(center_x - width / 2.0))
    for y in range(ground - height, ground):
        for x in range(x0, x0 + width):
            img.set_pixel(x, y, BODY)
    if shadow:
        for y in range(ground, ground + shadow_depth):
            for x in range(x0 - 2, x0 + width + 2):
                img.set_pixel(x, y, SOFT)
    if speck:
        img.set_pixel(speck[0], speck[1], BODY)
    return img


def make_strip(frames: Sequence[RGBAImage]) -> RGBAImage:
    w, h = frames[0].width, frames[0].height
    sheet = RGBAImage.new(w * len(frames), h)
    for i, frame in enumerate(frames):
        sheet.paste(frame, i * w, 0)
    return sheet


def write_strip(path: Path, frames: Sequence[RGBAImage]) -> Path:
    save_image(path, make_strip(frames))
    return path


def project_from_images(images_by_anim, root: Path, *, fps: float = 10.0) -> Project:
    """Write one strip per animation and build a :class:`Project` for them."""
    animations: List[AnimationInput] = []
    root.mkdir(parents=True, exist_ok=True)
    for name, frames in images_by_anim.items():
        path = root / f"{name}.png"
        write_strip(path, frames)
        w, h = frames[0].width, frames[0].height
        refs = [
            FrameRef(anim=name, index=i, path=path, rect=_rect(i * w, 0, w, h), label=f"{name}#{i}")
            for i in range(len(frames))
        ]
        animations.append(
            AnimationInput(name=name, frames=refs, fps=fps, kind="sheet", sheet_path=path, frame_size=(w, h))
        )
    return Project(name="test", animations=animations, root=root)


def _rect(x: int, y: int, w: int, h: int):
    from anchorpivot.mask import Rect

    return Rect(x, y, x + w, y + h)
