"""Pixel baking: write normalised frames and repacked sheets."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .image import RGBAImage
from .layout import Layout, Placement
from .mask import Rect
from .pngio import save_image
from .solver import Solution
from .sources import SHEET_SIDECAR_FORMAT, SHEET_SIDECAR_NAME, AnimationInput, ImageCache, Project

SHEET_LAYOUTS = ("strip", "grid", "column", "none")


@dataclass
class BakeOptions:
    sheet: str = "strip"  # strip | grid | column | none
    columns: Optional[int] = None
    spacing: int = 0
    margin: int = 0
    write_frames: bool = False
    frames_dir: str = "frames"
    sheets_dir: str = "sheets"
    sheet_suffix: str = ""
    dry_run: bool = False

    def to_dict(self) -> Dict[str, object]:
        return dict(self.__dict__)


@dataclass
class BakedFrame:
    anim: str
    index: int
    cell: Rect  # position inside the output sheet
    placement: Placement
    frame_path: Optional[Path] = None

    def to_dict(self) -> Dict[str, object]:
        data = {
            "index": self.index,
            "cell": self.cell.to_dict(),
            "paste_offset": [self.placement.dx, self.placement.dy],
            "subpixel": [round(v, 4) for v in self.placement.residual],
        }
        if self.frame_path is not None:
            data["file"] = self.frame_path.name
        return data


@dataclass
class BakedAnimation:
    name: str
    frame_size: Tuple[int, int]
    columns: int
    rows: int
    fps: float
    loop: bool
    frames: List[BakedFrame] = field(default_factory=list)
    sheet_path: Optional[Path] = None
    sheet_size: Tuple[int, int] = (0, 0)

    def to_dict(self, root: Optional[Path] = None) -> Dict[str, object]:
        sheet = None
        if self.sheet_path is not None:
            sheet = str(self.sheet_path.relative_to(root)) if root else str(self.sheet_path)
        return {
            "name": self.name,
            "sheet": sheet,
            "sheet_size": list(self.sheet_size),
            "frame_size": list(self.frame_size),
            "columns": self.columns,
            "rows": self.rows,
            "fps": self.fps,
            "loop": self.loop,
            "frames": [f.to_dict() for f in self.frames],
        }


@dataclass
class BakeResult:
    animations: List[BakedAnimation] = field(default_factory=list)
    files: List[Path] = field(default_factory=list)
    clipped: int = 0
    out_dir: Path = field(default_factory=Path)

    def animation(self, name: str) -> Optional[BakedAnimation]:
        for anim in self.animations:
            if anim.name == name:
                return anim
        return None

    def to_dict(self, root: Optional[Path] = None) -> Dict[str, object]:
        return {
            "clipped_frames": self.clipped,
            "animations": [a.to_dict(root) for a in self.animations],
        }


def render_frame(
    frame_image: RGBAImage,
    placement: Placement,
    canvas: Tuple[int, int],
) -> Tuple[RGBAImage, bool]:
    """Paste one source frame into its aligned output canvas."""
    out = RGBAImage.new(canvas[0], canvas[1])
    clipped = out.paste(frame_image, placement.dx, placement.dy)
    return out, clipped


def bake(
    project: Project,
    solution: Solution,
    layout: Layout,
    out_dir: Path,
    *,
    options: Optional[BakeOptions] = None,
    cache: Optional[ImageCache] = None,
) -> BakeResult:
    """Write aligned frames/sheets under ``out_dir``."""
    opts = options or BakeOptions()
    cache = cache or ImageCache()
    out_dir = Path(out_dir)
    result = BakeResult(out_dir=out_dir)

    for anim_input in project.animations:
        anim_solution = solution.animation(anim_input.name)
        if anim_solution is None:
            continue
        canvas = layout.canvas_for(anim_input.name)
        images: List[RGBAImage] = []
        clipped_flags: List[bool] = []
        for frame in anim_solution.frames:
            ref = _frame_ref(anim_input, frame.index)
            placement = layout.placement(anim_input.name, frame.index)
            source = ref.load(cache) if ref else RGBAImage.new(*canvas)
            image, clipped = render_frame(source, placement, canvas)
            images.append(image)
            clipped_flags.append(clipped or placement.clipped)
        result.clipped += sum(1 for c in clipped_flags if c)

        baked = _pack_animation(
            anim_input,
            anim_solution.fps,
            anim_solution.loop,
            images,
            [layout.placement(anim_input.name, f.index) for f in anim_solution.frames],
            canvas,
            out_dir,
            opts,
            result,
        )
        result.animations.append(baked)
    sidecar = _write_sheet_sidecar(result, layout, out_dir, opts)
    if sidecar is not None:
        result.files.append(sidecar)
    return result


def _write_sheet_sidecar(result: BakeResult, layout: Layout, out_dir: Path, opts: BakeOptions) -> Optional[Path]:
    """Record the cell size next to the sheets so they can be read back.

    Tightly packed sheets are genuinely ambiguous - a 36x14 strip could be 2,
    3 or 6 frames - so a baked folder carries a small hidden index.  It lets
    ``anchor-pivot doctor build/sheets`` work with no extra flags.
    """
    sheets = [a for a in result.animations if a.sheet_path is not None]
    if opts.dry_run or not sheets:
        return None
    data = {
        "format": SHEET_SIDECAR_FORMAT,
        "canvas": [layout.width, layout.height],
        "pivot": [round(layout.pivot[0], 4), round(layout.pivot[1], 4)],
        "sheets": {
            anim.sheet_path.name: {  # type: ignore[union-attr]
                "animation": anim.name,
                "frame_size": list(anim.frame_size),
                "frames": len(anim.frames),
                "columns": anim.columns,
                "rows": anim.rows,
                "margin": opts.margin,
                "spacing": opts.spacing,
                "fps": anim.fps,
                "loop": anim.loop,
            }
            for anim in sorted(sheets, key=lambda a: a.name)
        },
    }
    path = out_dir / opts.sheets_dir / SHEET_SIDECAR_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def _frame_ref(anim_input: AnimationInput, index: int):
    for ref in anim_input.frames:
        if ref.index == index:
            return ref
    return None


def _grid_shape(count: int, opts: BakeOptions) -> Tuple[int, int]:
    if count <= 0:
        return (0, 0)
    mode = (opts.sheet or "strip").lower()
    if opts.columns:
        cols = max(1, int(opts.columns))
    elif mode == "grid":
        cols = max(1, int(math.ceil(math.sqrt(count))))
    elif mode == "column":
        cols = 1
    else:  # strip
        cols = count
    rows = int(math.ceil(count / cols))
    return (cols, rows)


def _pack_animation(
    anim_input: AnimationInput,
    fps: float,
    loop: bool,
    images: List[RGBAImage],
    placements: List[Placement],
    canvas: Tuple[int, int],
    out_dir: Path,
    opts: BakeOptions,
    result: BakeResult,
) -> BakedAnimation:
    count = len(images)
    cols, rows = _grid_shape(count, opts)
    baked = BakedAnimation(
        name=anim_input.name,
        frame_size=canvas,
        columns=cols,
        rows=rows,
        fps=fps,
        loop=loop,
    )

    write_sheet = (opts.sheet or "strip").lower() != "none" and count > 0
    sheet: Optional[RGBAImage] = None
    if write_sheet:
        sheet_w = opts.margin * 2 + cols * canvas[0] + max(0, cols - 1) * opts.spacing
        sheet_h = opts.margin * 2 + rows * canvas[1] + max(0, rows - 1) * opts.spacing
        sheet = RGBAImage.new(sheet_w, sheet_h)
        baked.sheet_size = (sheet_w, sheet_h)

    for i, (image, placement) in enumerate(zip(images, placements)):
        col, row = i % cols if cols else 0, i // cols if cols else 0
        x = opts.margin + col * (canvas[0] + opts.spacing)
        y = opts.margin + row * (canvas[1] + opts.spacing)
        cell = Rect(x, y, x + canvas[0], y + canvas[1])
        frame_path: Optional[Path] = None
        if sheet is not None:
            sheet.paste(image, x, y)
        if opts.write_frames:
            frame_path = out_dir / opts.frames_dir / anim_input.name / f"{anim_input.name}_{i:03d}.png"
            if not opts.dry_run:
                save_image(frame_path, image)
            result.files.append(frame_path)
        baked.frames.append(BakedFrame(anim=anim_input.name, index=i, cell=cell, placement=placement, frame_path=frame_path))

    if sheet is not None:
        sheet_path = out_dir / opts.sheets_dir / f"{anim_input.name}{opts.sheet_suffix}.png"
        if not opts.dry_run:
            save_image(sheet_path, sheet)
        baked.sheet_path = sheet_path
        result.files.append(sheet_path)
    return baked
