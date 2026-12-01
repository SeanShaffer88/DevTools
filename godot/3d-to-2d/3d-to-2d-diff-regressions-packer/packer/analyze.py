"""Per-frame image analysis: pixel diff, bounding box / crop shift, palette.

Everything works on RGBA numpy arrays sliced out of a sprite sheet using a
SheetSpec grid. No Blender or Godot required — plain PNGs in, numbers out.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, asdict

import numpy as np
from PIL import Image

from .config import SheetSpec


# ------------------------------------------------------------------ images
def load_rgba(path) -> np.ndarray:
    """Load any image as an (H, W, 4) uint8 RGBA array."""
    with Image.open(path) as im:
        return np.asarray(im.convert("RGBA")).copy()


def sheet_geometry(arr: np.ndarray, spec: SheetSpec) -> tuple[int, int, int]:
    """Return (columns, rows, frame_count) for a sheet array."""
    h, w = arr.shape[:2]
    fw, fh = spec.frame_width, spec.frame_height
    cols = spec.columns or max(1, (w - 2 * spec.margin + spec.spacing) // (fw + spec.spacing))
    rows = spec.rows or max(1, (h - 2 * spec.margin + spec.spacing) // (fh + spec.spacing))
    return cols, rows, cols * rows


def slice_frames(arr: np.ndarray, spec: SheetSpec) -> list[np.ndarray]:
    """Cut a sheet into frame arrays (row-major)."""
    cols, rows, _ = sheet_geometry(arr, spec)
    frames = []
    for i in range(cols * rows):
        r, c = divmod(i, cols)
        x = spec.margin + c * (spec.frame_width + spec.spacing)
        y = spec.margin + r * (spec.frame_height + spec.spacing)
        frames.append(arr[y:y + spec.frame_height, x:x + spec.frame_width])
    return frames


def frame_rect(spec: SheetSpec, index: int) -> tuple[int, int, int, int]:
    cols = spec.columns or 1
    r, c = divmod(index, cols)
    x = spec.margin + c * (spec.frame_width + spec.spacing)
    y = spec.margin + r * (spec.frame_height + spec.spacing)
    return x, y, spec.frame_width, spec.frame_height


# ------------------------------------------------------------------- bbox
@dataclass
class BBox:
    x0: int = 0
    y0: int = 0
    x1: int = -1   # inclusive; x1 < x0 means empty
    y1: int = -1

    @property
    def empty(self) -> bool:
        return self.x1 < self.x0 or self.y1 < self.y0

    @property
    def width(self) -> int:
        return 0 if self.empty else self.x1 - self.x0 + 1

    @property
    def height(self) -> int:
        return 0 if self.empty else self.y1 - self.y0 + 1

    @property
    def centroid(self) -> tuple[float, float]:
        if self.empty:
            return (0.0, 0.0)
        return ((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2)

    def touches_edge(self, w: int, h: int) -> bool:
        """True when content reaches the frame border — a cropping risk."""
        return not self.empty and (self.x0 == 0 or self.y0 == 0
                                    or self.x1 == w - 1 or self.y1 == h - 1)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["empty"] = self.empty
        d["width"], d["height"] = self.width, self.height
        cx, cy = self.centroid
        d["cx"], d["cy"] = round(cx, 2), round(cy, 2)
        return d


def content_bbox(frame: np.ndarray, alpha_threshold: int = 16) -> BBox:
    mask = frame[..., 3] > alpha_threshold
    if not mask.any():
        return BBox()
    ys, xs = np.nonzero(mask)
    return BBox(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


# ----------------------------------------------------------------- palette
def dominant_colors(frame: np.ndarray, top_k: int = 6,
                    alpha_threshold: int = 16) -> list[dict]:
    """Top-K colors of the opaque pixels, quantized to 5 bits/channel.

    Quantization keeps near-identical shading steps from splintering the
    palette, which is what makes drift numbers stable frame-to-frame.
    """
    px = frame.reshape(-1, 4)
    px = px[px[:, 3] > alpha_threshold]
    if len(px) == 0:
        return []
    q = (px[:, :3] >> 3).astype(np.uint32)
    keys = (q[:, 0] << 10) | (q[:, 1] << 5) | q[:, 2]
    uniq, counts = np.unique(keys, return_counts=True)
    order = np.argsort(-counts)[:top_k]
    out = []
    for i in order:
        k = int(uniq[i])
        rgb = [((k >> 10) & 31) * 8 + 4, ((k >> 5) & 31) * 8 + 4, (k & 31) * 8 + 4]
        out.append({"rgb": rgb, "hex": "#%02x%02x%02x" % tuple(rgb),
                    "share": round(float(counts[i]) / len(px), 4)})
    return out


def palette_drift(old: list[dict], new: list[dict]) -> dict:
    """Match each old palette color to its nearest new color.

    Returns mean nearest-neighbor RGB distance (0 when both empty), the
    share-weighted drift, and colors that appeared/vanished entirely.
    """
    if not old and not new:
        return {"drift": 0.0, "weighted_drift": 0.0, "appeared": [], "vanished": []}
    if not old or not new:
        return {"drift": 255.0, "weighted_drift": 255.0,
                "appeared": [c["hex"] for c in new], "vanished": [c["hex"] for c in old]}

    def nearest(c, palette):
        a = np.array(c["rgb"], dtype=float)
        return min(float(np.linalg.norm(a - np.array(p["rgb"], dtype=float)))
                   for p in palette)

    dists = [nearest(c, new) for c in old]
    weighted = sum(d * c["share"] for d, c in zip(dists, old)) / max(1e-9, sum(c["share"] for c in old))
    appeared = [c["hex"] for c in new if nearest(c, old) > 32]
    vanished = [c["hex"] for c in old if nearest(c, new) > 32]
    return {"drift": round(float(np.mean(dists)), 2),
            "weighted_drift": round(float(weighted), 2),
            "appeared": appeared, "vanished": vanished}


# ------------------------------------------------------------- pixel diff
def dhash(frame: np.ndarray, size: int = 8) -> str:
    """Perceptual difference hash (hex) — cheap 'looks different?' signal."""
    a = frame[..., 3:].astype(float) / 255.0
    rgb = (frame[..., :3].astype(float) * a).astype(np.uint8)
    im = Image.fromarray(rgb).convert("L").resize((size + 1, size), Image.BILINEAR)
    px = np.asarray(im, dtype=int)
    bits = (px[:, 1:] > px[:, :-1]).flatten()
    return "%016x" % int("".join("1" if b else "0" for b in bits), 2)


def hamming_hex(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
