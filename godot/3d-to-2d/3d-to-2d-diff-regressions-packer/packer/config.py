"""packer.toml loading, defaults and validation.

A minimal config:

    [sheet]
    frame_width = 128
    frame_height = 128
    columns = 8

    [[animations]]
    name = "idle"
    row = 0
    frames = 4

    [[assets]]
    name = "knight"
    blend = "art/knight.blend"
    candidate = ".packer/staging/knight.png"   # freshly baked sheet
    target = "game/sprites/knight.png"          # file Godot scenes use
    godot_res = "res://sprites/knight.png"
"""
from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Thresholds:
    pixel_tolerance: int = 10          # per-channel delta counted as "changed"
    warn_change_ratio: float = 0.02    # fraction of frame pixels changed
    fail_change_ratio: float = 0.45
    warn_bbox_shift_px: int = 2        # bbox origin/centroid movement
    fail_bbox_shift_px: int = 8
    warn_palette_drift: float = 10.0   # mean RGB distance of matched palette colors
    fail_palette_drift: float = 28.0
    warn_alpha_delta: float = 0.03     # opaque-coverage change (fraction)
    fail_alpha_delta: float = 0.20
    alpha_threshold: int = 16          # alpha above this = "content"


@dataclass
class SheetSpec:
    frame_width: int = 128
    frame_height: int = 128
    columns: int = 0        # 0 = infer from image width
    rows: int = 0           # 0 = infer
    margin: int = 0
    spacing: int = 0

    @classmethod
    def from_dict(cls, d: dict) -> "SheetSpec":
        return cls(**{k: int(v) for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class Animation:
    name: str
    row: int = 0
    frames: int = 1
    fps: float = 8.0
    loop: bool = True
    start_frame: int | None = None  # explicit first frame index overrides row

    def frame_indices(self, spec: SheetSpec) -> list[int]:
        if self.start_frame is not None:
            return [self.start_frame + i for i in range(self.frames)]
        cols = spec.columns or 1
        return [self.row * cols + i for i in range(self.frames)]


@dataclass
class Asset:
    name: str
    blend: str = ""
    candidate: str = ""
    baseline: str = ""      # default: <target> itself (last promoted build)
    target: str = ""
    godot_res: str = ""

    def resolved_baseline(self) -> str:
        return self.baseline or self.target


@dataclass
class BakeSpec:
    blender: str = "blender"
    directions: int = 1            # camera angles rendered per animation frame
    engine: str = "BLENDER_EEVEE_NEXT"
    frames_dir: str = ".packer/frames"


@dataclass
class Config:
    root: Path = Path(".")
    sheet: SheetSpec = field(default_factory=SheetSpec)
    thresholds: Thresholds = field(default_factory=Thresholds)
    animations: list[Animation] = field(default_factory=list)
    assets: list[Asset] = field(default_factory=list)
    bake: BakeSpec = field(default_factory=BakeSpec)
    godot_project: str = "game"
    staging_dir: str = ".packer/staging"
    state_dir: str = ".packer"
    auto_promote: bool = False     # watch mode: promote PASS/WARN automatically
    config_path: Path | None = None

    # -- loading ---------------------------------------------------------
    @classmethod
    def load(cls, path: str | Path = "packer.toml") -> "Config":
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(
                f"config not found: {p} — run `packer init` or pass --config")
        raw = tomllib.loads(p.read_text(encoding="utf-8")) if p.suffix != ".json" \
            else json.loads(p.read_text(encoding="utf-8"))
        cfg = cls(root=p.parent.resolve(), config_path=p.resolve())
        proj = raw.get("project", {})
        cfg.godot_project = proj.get("godot_project", cfg.godot_project)
        cfg.staging_dir = proj.get("staging_dir", cfg.staging_dir)
        cfg.state_dir = proj.get("state_dir", cfg.state_dir)
        cfg.auto_promote = bool(proj.get("auto_promote", False))
        if "sheet" in raw:
            cfg.sheet = SheetSpec.from_dict(raw["sheet"])
        if "thresholds" in raw:
            t = raw["thresholds"]
            cfg.thresholds = Thresholds(**{k: v for k, v in t.items()
                                           if k in Thresholds.__dataclass_fields__})
        if "bake" in raw:
            b = raw["bake"]
            cfg.bake = BakeSpec(**{k: v for k, v in b.items()
                                   if k in BakeSpec.__dataclass_fields__})
        cfg.animations = [Animation(**a) for a in raw.get("animations", [])]
        cfg.assets = [Asset(**a) for a in raw.get("assets", [])]
        cfg.validate()
        return cfg

    def validate(self) -> None:
        if self.sheet.frame_width <= 0 or self.sheet.frame_height <= 0:
            raise ValueError("sheet.frame_width/frame_height must be > 0")
        t = self.thresholds
        if not (0 <= t.warn_change_ratio <= t.fail_change_ratio <= 1):
            raise ValueError("thresholds: need warn_change_ratio <= fail_change_ratio")
        for a in self.assets:
            if not a.target and not a.candidate:
                raise ValueError(f"asset {a.name!r} needs at least a candidate or target")

    def abspath(self, rel: str) -> Path:
        p = Path(rel)
        return p if p.is_absolute() else self.root / p

    def animation_for_frame(self, index: int) -> Animation | None:
        for anim in self.animations:
            if index in anim.frame_indices(self.sheet):
                return anim
        return None


DEFAULT_TOML = '''\
# 3D-to-2D Diff & Regressions Packer — packer.toml
[project]
godot_project = "game"          # folder containing project.godot
staging_dir   = ".packer/staging"
auto_promote  = false           # watch mode: promote automatically when gate passes

[sheet]
frame_width  = 128
frame_height = 128
columns      = 8                # 0 = infer from sheet width
margin = 0
spacing = 0

[thresholds]
pixel_tolerance    = 10
warn_change_ratio  = 0.02
fail_change_ratio  = 0.45
warn_bbox_shift_px = 2
fail_bbox_shift_px = 8
warn_palette_drift = 10.0
fail_palette_drift = 28.0
warn_alpha_delta   = 0.03
fail_alpha_delta   = 0.20

[bake]
blender = "blender"
directions = 1

[[animations]]
name = "idle"
row = 0
frames = 4
fps = 6.0

[[animations]]
name = "run"
row = 1
frames = 4
fps = 10.0

[[assets]]
name = "knight"
blend = "art/knight.blend"
candidate = ".packer/staging/knight.png"
target = "game/sprites/knight.png"     # the file your Godot scenes point to
godot_res = "res://sprites/knight.png"
'''
