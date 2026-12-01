"""Godot-facing output: a machine manifest + a SpriteFrames .tres.

The .tres uses Godot 4 text-resource format: one AtlasTexture per frame
(region cut from the sheet) and a SpriteFrames resource with one animation
per config row — drop it next to the promoted PNG and reference it from an
AnimatedSprite2D. The JSON manifest is the contract tests/tools can assert
on without parsing Godot's format.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import analyze
from .config import Config


def build_manifest(cfg: Config, asset, sheet_path: Path, report_dict: dict | None,
                   sha: str) -> dict:
    spec = cfg.sheet
    arr = analyze.load_rgba(sheet_path)
    cols, rows, count = analyze.sheet_geometry(arr, spec)
    frames = []
    for i in range(count):
        x, y, w, h = analyze.frame_rect(
            type(spec)(**{**spec.__dict__, "columns": cols}), i)
        frames.append({"index": i, "region": [x, y, w, h]})
    animations = []
    for anim in cfg.animations:
        idx = [i for i in anim.frame_indices(
            type(spec)(**{**spec.__dict__, "columns": cols})) if i < count]
        animations.append({"name": anim.name, "fps": anim.fps, "loop": anim.loop,
                           "frames": idx})
    return {
        "asset": asset.name,
        "godot_resource": asset.godot_res or f"res://{Path(asset.target).name}",
        "sheet_size": [int(arr.shape[1]), int(arr.shape[0])],
        "frame_size": [spec.frame_width, spec.frame_height],
        "columns": cols, "rows": rows, "frame_count": count,
        "sha256": sha,
        "verdict": (report_dict or {}).get("verdict", ""),
        "frames": frames,
        "animations": animations,
    }


def spriteframes_tres(cfg: Config, asset, manifest: dict) -> str:
    """Render the Godot 4 SpriteFrames resource text."""
    res = manifest["godot_resource"]
    cols = manifest["columns"]
    ext_id = "1_sheet"
    lines = [
        '[gd_resource type="SpriteFrames" load_steps=%d format=3]'
        % (manifest["frame_count"] + 2),
        "",
        f'[ext_resource type="Texture2D" path="{res}" id="{ext_id}"]',
        "",
    ]
    sub_ids = {}
    for fr in manifest["frames"]:
        sid = f"Atlas_{fr['index']}"
        sub_ids[fr["index"]] = sid
        x, y, w, h = fr["region"]
        lines += [
            f'[sub_resource type="AtlasTexture" id="{sid}"]',
            f'atlas = ExtResource("{ext_id}")',
            f"region = Rect2({x}, {y}, {w}, {h})",
            "",
        ]
    lines.append('[resource]')
    lines.append("animations = [")
    anims = manifest["animations"] or [
        {"name": "default", "fps": 8.0, "loop": True,
         "frames": [f["index"] for f in manifest["frames"]]}]
    for ai, anim in enumerate(anims):
        lines.append("{")
        lines.append('"frames": [')
        for fi in anim["frames"]:
            lines.append('{\n"duration": 1.0,\n"texture": SubResource("%s")\n},'
                         % sub_ids[fi])
        lines.append("],")
        lines.append(f'"loop": {str(anim["loop"]).lower()},')
        lines.append(f'"name": &"{anim["name"]}",')
        lines.append(f'"speed": {float(anim["fps"])}')
        lines.append("}," if ai < len(anims) - 1 else "}")
    lines.append("]")
    return "\n".join(lines) + "\n"


def write_godot_outputs(cfg: Config, asset, sheet_path: Path,
                        report_dict: dict | None) -> dict:
    """Write <name>.manifest.json + <name>.spriteframes.tres beside the sheet."""
    sha = analyze.sha256_file(sheet_path)
    manifest = build_manifest(cfg, asset, sheet_path, report_dict, sha)
    stem = sheet_path.with_suffix("")
    manifest_path = Path(f"{stem}.manifest.json")
    tres_path = Path(f"{stem}.spriteframes.tres")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    tres_path.write_text(spriteframes_tres(cfg, asset, manifest), encoding="utf-8")
    return {"manifest": str(manifest_path), "spriteframes": str(tres_path),
            "manifest_data": manifest}
