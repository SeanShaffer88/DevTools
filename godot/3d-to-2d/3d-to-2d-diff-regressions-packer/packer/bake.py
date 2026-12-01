"""Baking: Blender renders frames, the packer tiles them into a sheet.

Two paths:
  * bake_blend()  — runs `blender -b file.blend --python bake_sprites.py`
    which renders PNG frames; we then tile them. Needs Blender installed.
  * pack_frames() — tiles an existing folder of PNG frames (also the
    fallback when frames were rendered/exported some other way).
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from .config import Config

BLENDER_SCRIPT = Path(__file__).resolve().parent.parent / "blender" / "bake_sprites.py"


def pack_frames(frames: list[Path], out: Path, cfg: Config) -> Path:
    """Tile frame PNGs (sorted) into one sheet honoring sheet geometry."""
    frames = sorted(frames)
    if not frames:
        raise FileNotFoundError("no frames to pack")
    spec = cfg.sheet
    fw, fh = spec.frame_width, spec.frame_height
    cols = spec.columns or len(frames)
    rows = (len(frames) + cols - 1) // cols
    W = 2 * spec.margin + cols * fw + (cols - 1) * spec.spacing
    H = 2 * spec.margin + rows * fh + (rows - 1) * spec.spacing
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i, fp in enumerate(frames):
        with Image.open(fp) as im:
            frame = im.convert("RGBA")
        if frame.size != (fw, fh):
            frame = frame.resize((fw, fh), Image.LANCZOS)
        r, c = divmod(i, cols)
        sheet.paste(frame, (spec.margin + c * (fw + spec.spacing),
                            spec.margin + r * (fh + spec.spacing)), frame)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def pack_frames_dir(frames_dir, out, cfg: Config) -> Path:
    files = [p for p in Path(frames_dir).glob("*.png")]
    if not files:
        raise FileNotFoundError(f"no PNG frames in {frames_dir}")
    return pack_frames(files, Path(out), cfg)


def find_blender(cfg: Config) -> str | None:
    exe = cfg.bake.blender
    return exe if Path(exe).exists() else shutil.which(exe)


def bake_blend(blend_path, out_sheet, cfg: Config, timeout: int = 1800) -> Path:
    """Render a .blend to a packed sheet. Raises with guidance if no Blender."""
    blender = find_blender(cfg)
    blend_path, out_sheet = Path(blend_path), Path(out_sheet)
    if blender is None:
        raise RuntimeError(
            "Blender not found (looked for %r). Install Blender or set "
            "[bake] blender = \"/path/to/blender\" in packer.toml. Meanwhile "
            "you can bake frames elsewhere and use `packer pack-frames`, or "
            "diff existing sheets with `packer check`." % cfg.bake.blender)
    if not blend_path.exists():
        raise FileNotFoundError(f"blend file not found: {blend_path}")
    if not BLENDER_SCRIPT.exists():
        raise FileNotFoundError(f"blender bake script missing: {BLENDER_SCRIPT}")

    frames_dir = cfg.abspath(cfg.bake.frames_dir) / blend_path.stem
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    cmd = [blender, "--background", str(blend_path), "--python", str(BLENDER_SCRIPT),
           "--", "--out", str(frames_dir),
           "--width", str(cfg.sheet.frame_width), "--height", str(cfg.sheet.frame_height),
           "--directions", str(cfg.bake.directions), "--engine", cfg.bake.engine]
    print("[bake]", " ".join(cmd), file=sys.stderr)
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-25:])
        raise RuntimeError(f"Blender bake failed (exit {proc.returncode}):\n{tail}")
    frames = sorted(frames_dir.glob("*.png"))
    if not frames:
        raise RuntimeError(f"Blender produced no frames in {frames_dir}:\n"
                           + "\n".join(proc.stdout.splitlines()[-15:]))
    return pack_frames(frames, out_sheet, cfg)
