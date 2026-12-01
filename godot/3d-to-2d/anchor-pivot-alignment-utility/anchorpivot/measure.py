"""Per-frame silhouette measurements.

Each rendered frame is reduced to a small bundle of numbers (:class:`FrameMetrics`)
that the solver uses to place pivots.  Nothing here looks at neighbouring
frames — cross-frame reasoning lives in :mod:`anchorpivot.solver`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Tuple

from .image import RGBAImage
from .mask import EMPTY_RECT, Mask, Rect, filter_mask


@dataclass
class MeasureOptions:
    """Tunables for silhouette extraction."""

    #: Alpha at/above which a pixel counts as *content* (soft FX included).
    alpha_threshold: int = 8
    #: Alpha at/above which a pixel counts as *body*.  Contact shadows, motion
    #: blur and glow usually sit below this, so the ground line ignores them.
    solid_threshold: int = 128
    #: How many rows above the lowest body row count as "the feet".
    foot_band: int = 3
    #: Discard blobs smaller than this (FX sparks, dust, stray AA pixels).
    min_component_area: int = 0
    #: Keep only the biggest blob (useful for weapon trails / particles).
    largest_component_only: bool = False

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class FrameMetrics:
    """Everything measurable about one rendered frame."""

    index: int
    source: str
    width: int
    height: int
    empty: bool = True
    # content (alpha_threshold) silhouette
    content: Rect = field(default_factory=lambda: EMPTY_RECT)
    # body (solid_threshold) silhouette
    body: Rect = field(default_factory=lambda: EMPTY_RECT)
    #: Continuous y of the lowest body pixel's bottom edge: the ground contact.
    ground: float = 0.0
    #: Continuous y of the highest body pixel's top edge.
    top: float = 0.0
    #: Alpha-weighted centre x of the foot band (where the character's weight is).
    foot_x: float = 0.0
    #: Horizontal extent of the foot band, ``(x0, x1)``.
    foot_span: Tuple[float, float] = (0.0, 0.0)
    #: Alpha-weighted centre of mass of the whole content silhouette.
    centroid: Tuple[float, float] = (0.0, 0.0)
    #: Pixel count and alpha mass of the content silhouette.
    area: int = 0
    weight: int = 0
    #: Number of disconnected blobs found before filtering.
    components: int = 1
    #: Content touching the canvas border: ``(left, top, right, bottom)``.
    touches: Tuple[bool, bool, bool, bool] = (False, False, False, False)

    # -------------------------------------------------------------- helpers
    @property
    def content_center(self) -> Tuple[float, float]:
        return self.content.center

    @property
    def body_center_x(self) -> float:
        return self.body.center[0] if not self.body.empty else self.content.center[0]

    @property
    def clipped(self) -> bool:
        return any(self.touches)

    def to_dict(self) -> Dict[str, object]:
        return {
            "index": self.index,
            "source": self.source,
            "size": [self.width, self.height],
            "empty": self.empty,
            "content_rect": self.content.to_dict(),
            "body_rect": self.body.to_dict(),
            "ground": round(self.ground, 4),
            "top": round(self.top, 4),
            "foot_x": round(self.foot_x, 4),
            "foot_span": [round(v, 4) for v in self.foot_span],
            "centroid": [round(v, 4) for v in self.centroid],
            "area": self.area,
            "weight": self.weight,
            "components": self.components,
            "touches": {
                "left": self.touches[0],
                "top": self.touches[1],
                "right": self.touches[2],
                "bottom": self.touches[3],
            },
        }


def measure_frame(image: RGBAImage, options: MeasureOptions, *, index: int = 0, source: str = "") -> FrameMetrics:
    """Measure a single frame."""
    alpha = image.alpha_bytes()
    metrics = FrameMetrics(index=index, source=source, width=image.width, height=image.height)

    content_mask = Mask.from_alpha(image.width, image.height, alpha, options.alpha_threshold)
    comps_before = len(content_mask.components()) if not content_mask.empty else 0
    content_mask, _comps = filter_mask(
        content_mask,
        min_area=options.min_component_area,
        largest_only=options.largest_component_only,
    )
    metrics.components = comps_before

    if content_mask.empty:
        metrics.empty = True
        metrics.ground = float(image.height)
        metrics.top = float(image.height)
        metrics.foot_x = image.width / 2.0
        metrics.centroid = (image.width / 2.0, image.height / 2.0)
        return metrics

    metrics.empty = False
    metrics.content = content_mask.bbox
    metrics.area = content_mask.area
    metrics.weight = content_mask.weight
    metrics.centroid = content_mask.centroid()
    metrics.touches = content_mask.touches_edges()

    # Body mask: restrict the content mask to sufficiently opaque pixels.
    solid = max(options.solid_threshold, options.alpha_threshold)
    if solid > options.alpha_threshold:
        body_bits = bytes(1 if (w >= solid) else 0 for w in content_mask.weights)
        body_mask = content_mask.with_bits(body_bits)
        if body_mask.empty:  # fully translucent sprite (ghost / fade frame)
            body_mask = content_mask
    else:
        body_mask = content_mask

    metrics.body = body_mask.bbox
    metrics.ground = float(body_mask.bbox.y1)
    metrics.top = float(body_mask.bbox.y0)

    band = max(1, options.foot_band)
    y1 = body_mask.bbox.y1
    y0 = max(body_mask.bbox.y0, y1 - band)
    foot_x, foot_weight, fx0, fx1 = body_mask.band_centroid_x(y0, y1)
    metrics.foot_x = foot_x
    metrics.foot_span = (float(fx0), float(fx1))
    if foot_weight <= 0:
        metrics.foot_x = body_mask.bbox.center[0]
        metrics.foot_span = (float(body_mask.bbox.x0), float(body_mask.bbox.x1))
    return metrics


def measure_frames(
    images: List[RGBAImage],
    options: MeasureOptions,
    *,
    sources: Optional[List[str]] = None,
) -> List[FrameMetrics]:
    out = []
    for i, image in enumerate(images):
        source = sources[i] if sources and i < len(sources) else f"frame_{i:03d}"
        out.append(measure_frame(image, options, index=i, source=source))
    return out
