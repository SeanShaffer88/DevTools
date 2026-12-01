"""Godot 4 ``SpriteFrames`` (.tres) emission.

Two flavours, both producing a resource you can drop straight onto an
``AnimatedSprite2D``:

``baked``
    Points at the sheets written by ``anchor-pivot bake``.  Every cell already
    has the pivot in the same place, so the frames are plain regions.

``margin`` (non-destructive)
    Points at your **original** art.  Each frame's region is its tight content
    rect, and ``AtlasTexture.margin`` re-pads it into the shared canvas - the
    same trick Godot's own "trim alpha border" import uses.  No pixels are
    rewritten, yet every frame reports the same size with the pivot in the
    same spot.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from ..bake import BakeResult
from ..layout import Layout
from ..mask import Rect
from ..solver import Solution
from ..sources import ImageCache, Project

_SAFE = re.compile(r"[^A-Za-z0-9_]+")


def _ident(text: str) -> str:
    out = _SAFE.sub("_", text).strip("_")
    return out or "res"


def _res_path(res_root: str, relative: Path) -> str:
    """Join a ``res://`` prefix with a project-relative path."""
    root = (res_root or "res://").strip()
    if root.startswith("res://"):
        root = "res://" + root[len("res://") :].strip("/")
    else:
        root = "res://" + root.strip("/")
    rel = str(relative).replace("\\", "/").strip("/")
    while rel.startswith("./"):
        rel = rel[2:]
    if not rel:
        return root
    return (root + "/" + rel) if not root.endswith("/") else root + rel


def _rect2(rect: Rect) -> str:
    return f"Rect2({rect.x0}, {rect.y0}, {rect.width}, {rect.height})"


def write_sprite_frames(
    path: Path,
    project: Project,
    solution: Solution,
    layout: Layout,
    *,
    mode: str = "baked",
    bake_result: Optional[BakeResult] = None,
    res_root: str = "res://",
    out_dir: Optional[Path] = None,
    cache: Optional[ImageCache] = None,
) -> Path:
    """Write a Godot 4 ``SpriteFrames`` resource."""
    mode = (mode or "baked").lower()
    if mode == "baked":
        if bake_result is None:
            raise ValueError("baked .tres export needs bake results (run the bake step first)")
        text = _baked_tres(project, solution, layout, bake_result, res_root, out_dir or Path("."))
    elif mode == "margin":
        text = _margin_tres(project, solution, layout, res_root, cache or ImageCache())
    else:
        raise ValueError(f"unknown tres mode '{mode}' (choices: baked, margin)")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# ---------------------------------------------------------------- flavours
def _baked_tres(
    project: Project,
    solution: Solution,
    layout: Layout,
    bake_result: BakeResult,
    res_root: str,
    out_dir: Path,
) -> str:
    ext: List[Tuple[str, str]] = []  # (id, res path)
    ext_index: Dict[str, str] = {}
    subs: List[str] = []
    animations: List[Tuple[str, List[str], bool, float]] = []

    for baked in bake_result.animations:
        if baked.sheet_path is None:
            continue
        rel = baked.sheet_path.relative_to(out_dir) if _is_relative(baked.sheet_path, out_dir) else baked.sheet_path.name
        res = _res_path(res_root, Path(rel))
        if res not in ext_index:
            ext_id = f"{len(ext) + 1}_{_ident(baked.name)}"
            ext_index[res] = ext_id
            ext.append((ext_id, res))
        ext_id = ext_index[res]
        frame_ids: List[str] = []
        for frame in baked.frames:
            sub_id = f"AtlasTexture_{_ident(baked.name)}_{frame.index:03d}"
            subs.append(
                f'[sub_resource type="AtlasTexture" id="{sub_id}"]\n'
                f'atlas = ExtResource("{ext_id}")\n'
                f"region = {_rect2(frame.cell)}\n"
            )
            frame_ids.append(sub_id)
        animations.append((baked.name, frame_ids, baked.loop, baked.fps))

    return _assemble(ext, subs, animations)


def _margin_tres(
    project: Project,
    solution: Solution,
    layout: Layout,
    res_root: str,
    cache: ImageCache,
) -> str:
    ext: List[Tuple[str, str]] = []
    ext_index: Dict[str, str] = {}
    subs: List[str] = []
    animations: List[Tuple[str, List[str], bool, float]] = []

    for anim in solution.animations:
        source = project.animation(anim.name)
        if source is None:
            continue
        canvas = layout.canvas_for(anim.name)
        frame_ids: List[str] = []
        for frame in anim.frames:
            ref = next((r for r in source.frames if r.index == frame.index), None)
            if ref is None:
                continue
            try:
                rel = ref.path.resolve().relative_to(project.root)
            except ValueError:
                rel = Path(ref.path.name)
            res = _res_path(res_root, rel)
            if res not in ext_index:
                ext_id = f"{len(ext) + 1}_{_ident(rel.stem)}"
                ext_index[res] = ext_id
                ext.append((ext_id, res))
            ext_id = ext_index[res]

            cell = ref.source_rect(cache)
            placement = layout.placement(anim.name, frame.index)
            content = frame.metrics.content
            if frame.metrics.empty:
                region = Rect(cell.x0, cell.y0, cell.x0 + 1, cell.y0 + 1)
                dest_x = dest_y = 0
            else:
                region = Rect(
                    cell.x0 + content.x0,
                    cell.y0 + content.y0,
                    cell.x0 + content.x1,
                    cell.y0 + content.y1,
                )
                dest_x = content.x0 + placement.dx
                dest_y = content.y0 + placement.dy
            # Clamp so the padded texture never reports a negative margin.
            dest_x = max(0, min(dest_x, max(0, canvas[0] - region.width)))
            dest_y = max(0, min(dest_y, max(0, canvas[1] - region.height)))
            margin_w = max(0, canvas[0] - region.width)
            margin_h = max(0, canvas[1] - region.height)
            sub_id = f"AtlasTexture_{_ident(anim.name)}_{frame.index:03d}"
            subs.append(
                f'[sub_resource type="AtlasTexture" id="{sub_id}"]\n'
                f'atlas = ExtResource("{ext_id}")\n'
                f"region = {_rect2(region)}\n"
                f"margin = Rect2({dest_x}, {dest_y}, {margin_w}, {margin_h})\n"
                f"filter_clip = false\n"
            )
            frame_ids.append(sub_id)
        animations.append((anim.name, frame_ids, anim.loop, anim.fps))
    return _assemble(ext, subs, animations)


def _assemble(
    ext: Sequence[Tuple[str, str]],
    subs: Sequence[str],
    animations: Sequence[Tuple[str, List[str], bool, float]],
) -> str:
    load_steps = len(ext) + len(subs) + 1
    lines: List[str] = [f'[gd_resource type="SpriteFrames" load_steps={load_steps} format=3]', ""]
    for ext_id, res in ext:
        lines.append(f'[ext_resource type="Texture2D" uid="" path="{res}" id="{ext_id}"]')
    if ext:
        lines.append("")
    for sub in subs:
        lines.append(sub)
    lines.append("[resource]")
    lines.append("animations = [" + ", ".join(_animation_block(*anim) for anim in animations) + "]")
    text = "\n".join(lines)
    return text.replace(' uid=""', "") + "\n"


def _animation_block(name: str, frame_ids: Sequence[str], loop: bool, fps: float) -> str:
    frames = ", ".join('{\n"duration": 1.0,\n"texture": SubResource("%s")\n}' % fid for fid in frame_ids)
    speed = fps if fps and fps > 0 else 10.0
    return (
        "{\n"
        f'"frames": [{frames}],\n'
        f'"loop": {"true" if loop else "false"},\n'
        f'"name": &"{name}",\n'
        f'"speed": {_num(speed)}\n'
        "}"
    )


def _num(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return f"{value:.1f}"
    return f"{value:.4f}".rstrip("0")


def _is_relative(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def sanity_check_margins(layout: Layout, solution: Solution) -> List[str]:
    """Warn when the margin flavour cannot represent a frame exactly."""
    problems: List[str] = []
    for anim in solution.animations:
        canvas = layout.canvas_for(anim.name)
        for frame in anim.frames:
            if frame.metrics.empty:
                continue
            placement = layout.placement(anim.name, frame.index)
            content = frame.metrics.content
            if content.x0 + placement.dx < 0 or content.y0 + placement.dy < 0:
                problems.append(f"{anim.name}#{frame.index}: content sits outside the canvas (negative margin)")
            elif content.x1 + placement.dx > canvas[0] or content.y1 + placement.dy > canvas[1]:
                problems.append(f"{anim.name}#{frame.index}: content overflows the canvas")
    return problems


def ceil_int(value: float) -> int:
    return int(math.ceil(value))
