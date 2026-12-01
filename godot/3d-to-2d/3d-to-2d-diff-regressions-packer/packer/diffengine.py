"""Compare a candidate sheet against the baseline and grade every frame.

A frame becomes a REGRESSION when something a human would call breakage
shows up: the sprite's bounding box jumped or resized, content newly clips
the frame edge, a frame went empty (or gained content), palette drifted past
the fail line, or a huge share of pixels changed. Smaller deltas are MINOR.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import analyze
from .config import Config


@dataclass
class FrameDiff:
    index: int
    animation: str = ""
    status: str = "unchanged"          # unchanged | minor | changed | regression
    reasons: list[str] = field(default_factory=list)
    changed_ratio: float = 0.0
    mean_abs_error: float = 0.0
    rmse: float = 0.0
    hash_distance: int = 0
    bbox_old: dict = field(default_factory=dict)
    bbox_new: dict = field(default_factory=dict)
    bbox_shift: float = 0.0            # centroid movement, px
    bbox_size_delta: tuple = (0, 0)
    clips_edge_old: bool = False
    clips_edge_new: bool = False
    alpha_old: float = 0.0
    alpha_new: float = 0.0
    palette_old: list = field(default_factory=list)
    palette_new: list = field(default_factory=list)
    palette: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = dict(self.__dict__)
        d["bbox_size_delta"] = list(self.bbox_size_delta)
        return d


@dataclass
class SheetReport:
    asset: str
    baseline: str
    candidate: str
    verdict: str = "PASS"              # PASS | WARN | FAIL
    frame_count: int = 0
    size_old: tuple = (0, 0)
    size_new: tuple = (0, 0)
    sha_old: str = ""
    sha_new: str = ""
    identical_file: bool = False
    geometry_changed: bool = False
    frames: list[FrameDiff] = field(default_factory=list)
    summary: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = dict(self.__dict__)
        d["frames"] = [f.to_dict() for f in self.frames]
        d["size_old"], d["size_new"] = list(self.size_old), list(self.size_new)
        return d

    @property
    def regressions(self) -> list[FrameDiff]:
        return [f for f in self.frames if f.status == "regression"]


def compare_frames(old: np.ndarray, new: np.ndarray, index: int,
                   cfg: Config, animation: str = "") -> FrameDiff:
    t = cfg.thresholds
    fd = FrameDiff(index=index, animation=animation)
    if old.shape != new.shape:
        fd.status, fd.reasons = "regression", [f"frame shape changed {old.shape} -> {new.shape}"]
        return fd

    delta = np.abs(old.astype(int) - new.astype(int))
    changed = (delta.max(axis=2) > t.pixel_tolerance)
    fd.changed_ratio = round(float(changed.mean()), 5)
    fd.mean_abs_error = round(float(delta.mean()), 3)
    fd.rmse = round(float(np.sqrt((delta.astype(float) ** 2).mean())), 3)
    fd.hash_distance = analyze.hamming_hex(analyze.dhash(old), analyze.dhash(new))

    bo, bn = analyze.content_bbox(old, t.alpha_threshold), analyze.content_bbox(new, t.alpha_threshold)
    fd.bbox_old, fd.bbox_new = bo.to_dict(), bn.to_dict()
    fd.bbox_size_delta = (bn.width - bo.width, bn.height - bo.height)
    co, cn = bo.centroid, bn.centroid
    fd.bbox_shift = round(float(np.hypot(cn[0] - co[0], cn[1] - co[1])), 2) \
        if not (bo.empty or bn.empty) else 0.0
    h, w = old.shape[:2]
    fd.clips_edge_old, fd.clips_edge_new = bo.touches_edge(w, h), bn.touches_edge(w, h)
    fd.alpha_old = round(float((old[..., 3] > t.alpha_threshold).mean()), 5)
    fd.alpha_new = round(float((new[..., 3] > t.alpha_threshold).mean()), 5)
    fd.palette_old = analyze.dominant_colors(old)
    fd.palette_new = analyze.dominant_colors(new)
    fd.palette = analyze.palette_drift(fd.palette_old, fd.palette_new)

    # ---- grading -------------------------------------------------------
    fail = warn = False
    if bo.empty != bn.empty:
        fail = True
        fd.reasons.append("frame became empty" if bn.empty else "empty frame gained content")
    if fd.changed_ratio >= t.fail_change_ratio:
        fail = True
        fd.reasons.append(f"{fd.changed_ratio:.0%} of pixels changed (>= fail {t.fail_change_ratio:.0%})")
    elif fd.changed_ratio >= t.warn_change_ratio:
        warn = True
        fd.reasons.append(f"{fd.changed_ratio:.1%} of pixels changed")
    if fd.bbox_shift >= t.fail_bbox_shift_px and not (bo.empty or bn.empty):
        fail = True
        fd.reasons.append(f"bounding box moved {fd.bbox_shift:.1f}px (crop/anchor shift)")
    elif fd.bbox_shift >= t.warn_bbox_shift_px and not (bo.empty or bn.empty):
        warn = True
        fd.reasons.append(f"bounding box moved {fd.bbox_shift:.1f}px")
    if any(abs(d) >= t.fail_bbox_shift_px for d in fd.bbox_size_delta) and not (bo.empty or bn.empty):
        fail = True
        fd.reasons.append(f"bounding box resized by {fd.bbox_size_delta[0]:+d}x{fd.bbox_size_delta[1]:+d}px")
    if fd.clips_edge_new and not fd.clips_edge_old:
        fail = True
        fd.reasons.append("content now touches the frame edge — likely cropped")
    # grade on the share-weighted drift: recoloring the whole armor matters,
    # a 3-pixel accent changing color does not
    drift = fd.palette.get("weighted_drift", fd.palette.get("drift", 0.0))
    if drift >= t.fail_palette_drift:
        fail = True
        fd.reasons.append(f"palette drift {drift:.1f} (colors moved/vanished)")
    elif drift >= t.warn_palette_drift:
        warn = True
        fd.reasons.append(f"palette drift {drift:.1f}")
    alpha_delta = abs(fd.alpha_new - fd.alpha_old)
    if alpha_delta >= t.fail_alpha_delta:
        fail = True
        fd.reasons.append(f"opaque coverage changed {alpha_delta:.0%}")
    elif alpha_delta >= t.warn_alpha_delta:
        warn = True
        fd.reasons.append(f"opaque coverage changed {alpha_delta:.1%}")

    fd.status = "regression" if fail else "changed" if warn else \
        "minor" if (fd.changed_ratio > 0 or fd.hash_distance > 0) else "unchanged"
    if fd.status == "minor" and not fd.reasons:
        fd.reasons.append("sub-threshold pixel differences")
    return fd


def compare_sheets(baseline, candidate, cfg: Config, asset_name: str = "") -> SheetReport:
    """Full old-vs-new comparison. Missing baseline = first build (all new)."""
    baseline, candidate = Path(baseline), Path(candidate)
    rep = SheetReport(asset=asset_name, baseline=str(baseline), candidate=str(candidate))
    if not candidate.exists():
        raise FileNotFoundError(f"candidate sheet not found: {candidate}")
    new = analyze.load_rgba(candidate)
    rep.sha_new = analyze.sha256_file(candidate)
    rep.size_new = (int(new.shape[1]), int(new.shape[0]))

    if not baseline.exists():
        frames = analyze.slice_frames(new, cfg.sheet)
        rep.frame_count = len(frames)
        rep.frames = [FrameDiff(index=i,
                                 animation=(cfg.animation_for_frame(i).name
                                            if cfg.animation_for_frame(i) else ""),
                                 status="changed", reasons=["first build — no baseline"],
                                 palette_new=analyze.dominant_colors(f))
                      for i, f in enumerate(frames)]
        rep.verdict = "WARN"
        rep.summary = {"note": "no baseline; candidate treated as first build",
                       "changed": len(frames), "regressions": 0}
        return rep

    old = analyze.load_rgba(baseline)
    rep.sha_old = analyze.sha256_file(baseline)
    rep.size_old = (int(old.shape[1]), int(old.shape[0]))
    rep.identical_file = rep.sha_old == rep.sha_new
    rep.geometry_changed = old.shape != new.shape

    spec = cfg.sheet
    if not spec.columns:
        spec = type(spec)(**{**spec.__dict__,
                              "columns": analyze.sheet_geometry(new, spec)[0]})
    old_frames, new_frames = analyze.slice_frames(old, spec), analyze.slice_frames(new, spec)
    n = max(len(old_frames), len(new_frames))
    rep.frame_count = n
    for i in range(n):
        anim = cfg.animation_for_frame(i)
        name = anim.name if anim else ""
        if i >= len(old_frames) or i >= len(new_frames):
            rep.frames.append(FrameDiff(index=i, animation=name, status="regression",
                                        reasons=["frame added/removed — sheet geometry changed"]))
            continue
        rep.frames.append(compare_frames(old_frames[i], new_frames[i], i, cfg, name))

    counts = {s: sum(1 for f in rep.frames if f.status == s)
              for s in ("unchanged", "minor", "changed", "regression")}
    rep.summary = {"unchanged": counts["unchanged"], "minor": counts["minor"],
                   "changed": counts["changed"], "regressions": counts["regression"],
                   "max_bbox_shift": max((f.bbox_shift for f in rep.frames), default=0.0),
                   "max_palette_drift": max((f.palette.get("weighted_drift", 0.0) for f in rep.frames), default=0.0),
                   "mean_change_ratio": round(float(np.mean([f.changed_ratio for f in rep.frames])) if rep.frames else 0.0, 5)}
    rep.verdict = "FAIL" if (counts["regression"] or rep.geometry_changed) \
        else "WARN" if counts["changed"] else "PASS"
    if rep.identical_file:
        rep.verdict = "PASS"
    return rep


# ------------------------------------------------------------ diff visuals
def diff_visual(old: np.ndarray, new: np.ndarray, tolerance: int = 10) -> Image.Image:
    """Amplified absolute difference: black = identical, hot = changed."""
    delta = np.abs(old.astype(int) - new.astype(int)).max(axis=2)
    hot = np.clip(delta * 3, 0, 255).astype(np.uint8)
    out = np.zeros((*hot.shape, 3), dtype=np.uint8)
    out[..., 0] = hot
    out[..., 1] = (hot // 3)
    changed = delta > tolerance
    out[changed] = [255, 40, 40]
    return Image.fromarray(out, "RGB")


def framed_thumbnail(frame: np.ndarray, bbox_dict: dict, size: int = 96) -> Image.Image:
    """Checkerboard-backed thumbnail with the content bbox drawn on it."""
    im = Image.fromarray(frame, "RGBA")
    bg = Image.new("RGBA", im.size, (40, 42, 48, 255))
    cell = 8
    px = bg.load()
    for y in range(im.height):
        for x in range(im.width):
            if (x // cell + y // cell) % 2:
                px[x, y] = (56, 58, 66, 255)
    bg.alpha_composite(im)
    if bbox_dict and not bbox_dict.get("empty", True):
        d = ImageDraw.Draw(bg)
        d.rectangle([bbox_dict["x0"], bbox_dict["y0"], bbox_dict["x1"], bbox_dict["y1"]],
                    outline=(255, 200, 40, 255), width=1)
    return bg.convert("RGB").resize((size, size), Image.NEAREST)
