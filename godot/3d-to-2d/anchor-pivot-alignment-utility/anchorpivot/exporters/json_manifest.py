"""The engine-agnostic pivot manifest."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from ..bake import BakeResult
from ..diagnostics import Issue
from ..layout import Layout
from ..solver import Solution
from ..sources import Project
from ..version import __version__

FORMAT_ID = "anchor-pivot/1"


def build_manifest(
    project: Project,
    solution: Solution,
    layout: Optional[Layout] = None,
    bake_result: Optional[BakeResult] = None,
    issues: Optional[Sequence[Issue]] = None,
    *,
    out_dir: Optional[Path] = None,
) -> Dict[str, object]:
    """Assemble everything the pipeline computed into one JSON-ready dict."""
    data: Dict[str, object] = {
        "format": FORMAT_ID,
        "generator": f"anchor-pivot {__version__}",
        "project": project.name,
        "source_root": str(project.root),
        "canonical_anchor_rel": [round(v, 4) for v in solution.canonical],
        "reference_animation": solution.reference,
        "options": solution.options.to_dict(),
        "cross_sheet": {k: round(v, 4) for k, v in (solution.cross or {}).items()},
    }
    if layout is not None:
        data["layout"] = layout.to_dict()
        data["usage"] = _usage_block(layout)

    anims: List[Dict[str, object]] = []
    for anim in solution.animations:
        anim_data = anim.to_dict()
        source = project.animation(anim.name)
        if source is not None:
            anim_data["source"] = {
                "kind": source.kind,
                "sheet": str(source.sheet_path) if source.sheet_path else None,
                "frames": [f.to_dict(project.root) for f in source.frames],
            }
        if layout is not None:
            canvas = layout.canvas_for(anim.name)
            pivot = layout.pivot_for(anim.name)
            anim_data["output"] = {
                "canvas": list(canvas),
                "pivot": [round(v, 4) for v in pivot],
            }
            for frame_data in anim_data.get("frames", []):  # type: ignore[union-attr]
                placement = layout.placements.get((anim.name, int(frame_data["index"])))  # type: ignore[index]
                if placement is not None:
                    frame_data["placement"] = placement.to_dict()  # type: ignore[index]
        if bake_result is not None:
            baked = bake_result.animation(anim.name)
            if baked is not None:
                anim_data["baked"] = baked.to_dict(out_dir)
        anims.append(anim_data)
    data["animations"] = anims

    if issues is not None:
        data["issues"] = [i.to_dict() for i in issues]
    return data


def _usage_block(layout: Layout) -> Dict[str, object]:
    px, py = layout.pivot
    centered = abs(px - layout.width / 2.0) < 1e-6 and abs(py - layout.height / 2.0) < 1e-6
    note = (
        "Pivot is the exact canvas centre: drop the sheets in with Godot's defaults "
        "(centered = true, offset = Vector2.ZERO) and every animation lines up."
        if centered
        else "Set Sprite2D.centered = false and Sprite2D.offset = -pivot, or use the per-frame sprite_offset values."
    )
    return {
        "godot_centered": centered,
        "godot_offset": [0, 0] if centered else [round(-px, 4), round(-py, 4)],
        "note": note,
    }


def write_manifest(path: Path, manifest: Dict[str, object], *, compact: bool = False) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(manifest, indent=None if compact else 2, separators=(",", ":") if compact else None)
    path.write_text(text + "\n", encoding="utf-8")
    return path


def load_manifest(path: Path) -> Dict[str, object]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
