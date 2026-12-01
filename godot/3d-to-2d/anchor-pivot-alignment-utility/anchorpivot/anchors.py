"""Anchor strategies: how a single frame's pivot point is measured."""

from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

from .measure import FrameMetrics

AnchorFn = Callable[[FrameMetrics], Tuple[float, float]]

#: Strategy -> short explanation (used by ``--help`` and the HTML report).
ANCHOR_HELP: Dict[str, str] = {
    "feet": "weighted centre of the foot band, on the ground line (default; best for characters)",
    "bottom-center": "centre of the body bounding box, on the ground line",
    "ground": "alias of bottom-center",
    "bbox-center": "centre of the content bounding box",
    "mass-center": "alpha-weighted centre of mass of the silhouette",
    "top-center": "centre of the body bounding box, on its top edge (hanging / ceiling props)",
    "canvas-center": "geometric centre of the source canvas (i.e. trust the renderer)",
    "fixed": "a constant point given with --fixed-anchor X,Y",
}

ANCHOR_CHOICES = tuple(ANCHOR_HELP)

#: Anchors whose y value is the character's ground contact.
GROUND_ANCHORS = frozenset({"feet", "bottom-center", "ground"})


def anchor_point(
    metrics: FrameMetrics,
    strategy: str = "feet",
    fixed: Optional[Tuple[float, float]] = None,
) -> Tuple[float, float]:
    """Measured pivot of a single frame, in source-frame pixel coordinates."""
    name = (strategy or "feet").strip().lower()
    if name in ("feet",):
        return (metrics.foot_x, metrics.ground)
    if name in ("bottom-center", "ground", "bottom_center"):
        return (metrics.body_center_x, metrics.ground)
    if name in ("bbox-center", "bbox_center"):
        return metrics.content.center
    if name in ("mass-center", "mass_center", "centroid"):
        return metrics.centroid
    if name in ("top-center", "top_center"):
        return (metrics.body_center_x, metrics.top)
    if name in ("canvas-center", "canvas_center"):
        return (metrics.width / 2.0, metrics.height / 2.0)
    if name == "fixed":
        if fixed is None:
            raise ValueError("--anchor fixed requires --fixed-anchor X,Y")
        return (float(fixed[0]), float(fixed[1]))
    raise ValueError(f"unknown anchor strategy '{strategy}' (choices: {', '.join(ANCHOR_CHOICES)})")


def normalize_anchor_name(strategy: str) -> str:
    name = (strategy or "feet").strip().lower().replace("_", "-")
    if name == "ground":
        return "bottom-center"
    if name == "centroid":
        return "mass-center"
    if name not in ANCHOR_CHOICES:
        raise ValueError(f"unknown anchor strategy '{strategy}' (choices: {', '.join(ANCHOR_CHOICES)})")
    return name


def is_ground_anchor(strategy: str) -> bool:
    return normalize_anchor_name(strategy) in GROUND_ANCHORS
