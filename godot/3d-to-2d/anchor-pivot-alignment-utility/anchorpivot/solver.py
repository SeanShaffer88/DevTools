"""Cross-frame / cross-sheet pivot solving.

The maths, in one place
-----------------------
Every measurement is expressed **relative to the frame centre**::

    anchor_rel = anchor - (frame_width / 2, frame_height / 2)

That is exactly the space Godot works in for a ``centered = true`` sprite, and
it makes sheets with different canvas sizes directly comparable.

For each animation a robust anchor ``A`` is estimated from its frames, and one
canonical anchor ``C`` is picked for the whole character (from the reference
animation, or the median across animations).  Then, per axis:

``preserve`` (rigid)
    every frame of the animation shifts by the same ``C - A``.  Intentional
    motion inside the animation (a jump arc, an attack lunge) survives
    untouched, while the sheet as a whole lands on the canonical pivot.

``flatten`` (per frame)
    each frame shifts by ``C - anchor_rel``.  Any wobble is removed - this is
    what kills a one-pixel hop in an idle or a drifting walk cycle.

``auto`` picks ``flatten`` when the *inlier* spread of the axis is smaller than
``jitter_tolerance`` (that much wobble is render noise, not animation) and
``preserve`` otherwise.

Finally ``sprite_offset = offset - C`` is the value to feed Godot's
``Sprite2D.offset`` / ``AnimatedSprite2D.offset`` so the canonical pivot lands
on the node origin without touching a single pixel.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import stats
from .anchors import anchor_point, is_ground_anchor, normalize_anchor_name
from .mask import Rect
from .measure import FrameMetrics
from .sources import AnimationInput, Project

Vec2 = Tuple[float, float]

MODES = ("auto", "rigid", "per-frame")
AXES = ("xy", "x", "y", "none")
POLICY_PRESERVE = "preserve"
POLICY_FLATTEN = "flatten"
POLICY_OFF = "off"


@dataclass
class SolveOptions:
    """Everything that steers the alignment solve."""

    anchor: str = "feet"
    mode: str = "auto"
    axes: str = "xy"
    #: Estimator for the ground line of ground-type anchors.
    ground_estimator: str = "contact"
    #: Estimator for non-ground anchors / the horizontal axis.
    center_estimator: str = "median"
    contact_tolerance: float = 1.5
    outlier_k: float = 3.0
    jitter_tolerance: float = 2.0
    reference_anim: Optional[str] = None
    canonical: Optional[Vec2] = None
    fixed_anchor: Optional[Vec2] = None
    remove_root_motion: bool = False
    #: Keep outlier frames on the animation-wide offset instead of pinning
    #: them individually.  ``None`` resolves to True for ``auto``/``rigid``
    #: and False for ``per-frame`` (where pinning everything is the point).
    hold_outliers: Optional[bool] = None

    def normalized(self) -> "SolveOptions":
        opts = SolveOptions(**self.__dict__)
        opts.anchor = normalize_anchor_name(self.anchor)
        opts.mode = (self.mode or "auto").strip().lower()
        if opts.mode not in MODES:
            raise ValueError(f"unknown mode '{self.mode}' (choices: {', '.join(MODES)})")
        opts.axes = (self.axes or "xy").strip().lower()
        if opts.axes not in AXES:
            raise ValueError(f"unknown axes '{self.axes}' (choices: {', '.join(AXES)})")
        if opts.hold_outliers is None:
            opts.hold_outliers = opts.mode != "per-frame"
        return opts

    def to_dict(self) -> Dict[str, object]:
        data = dict(self.__dict__)
        for key in ("canonical", "fixed_anchor"):
            if data.get(key) is not None:
                data[key] = [round(float(v), 4) for v in data[key]]  # type: ignore[index]
        return data


@dataclass
class FrameSolution:
    index: int
    label: str
    metrics: FrameMetrics
    anchor: Vec2 = (0.0, 0.0)
    anchor_rel: Vec2 = (0.0, 0.0)
    offset: Vec2 = (0.0, 0.0)
    sprite_offset: Vec2 = (0.0, 0.0)
    aligned_rel: Vec2 = (0.0, 0.0)
    contact: bool = False
    inlier: Tuple[bool, bool] = (True, True)
    flags: List[str] = field(default_factory=list)

    @property
    def size(self) -> Tuple[int, int]:
        return (self.metrics.width, self.metrics.height)

    @property
    def center(self) -> Vec2:
        return (self.metrics.width / 2.0, self.metrics.height / 2.0)

    def content_rect_rel_pivot(self) -> Tuple[float, float, float, float]:
        """Content rect relative to the canonical pivot (continuous coords)."""
        cx, cy = self.center
        ox, oy = self.sprite_offset
        rect = self.metrics.content
        return (rect.x0 - cx + ox, rect.y0 - cy + oy, rect.x1 - cx + ox, rect.y1 - cy + oy)

    def to_dict(self) -> Dict[str, object]:
        return {
            "index": self.index,
            "label": self.label,
            "anchor": [round(v, 4) for v in self.anchor],
            "anchor_rel": [round(v, 4) for v in self.anchor_rel],
            "offset": [round(v, 4) for v in self.offset],
            "sprite_offset": [round(v, 4) for v in self.sprite_offset],
            "contact": self.contact,
            "flags": list(self.flags),
            "metrics": self.metrics.to_dict(),
        }


@dataclass
class AnimationSolution:
    name: str
    frames: List[FrameSolution] = field(default_factory=list)
    anchor_rel: Vec2 = (0.0, 0.0)
    ground_rel: float = 0.0
    offset: Vec2 = (0.0, 0.0)
    policy: Tuple[str, str] = (POLICY_PRESERVE, POLICY_PRESERVE)
    contact_frames: int = 0
    fps: float = 10.0
    loop: bool = True
    #: Source pixels were already baked/trimmed by this tool.
    trimmed: bool = False
    frame_sizes: List[Tuple[int, int]] = field(default_factory=list)
    before: Dict[str, float] = field(default_factory=dict)
    after: Dict[str, float] = field(default_factory=dict)
    root_motion: Dict[str, float] = field(default_factory=dict)

    @property
    def frame_count(self) -> int:
        return len(self.frames)

    @property
    def uniform_size(self) -> Optional[Tuple[int, int]]:
        sizes = set(self.frame_sizes)
        return self.frame_sizes[0] if len(sizes) == 1 else None

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "frame_count": self.frame_count,
            "fps": self.fps,
            "loop": self.loop,
            "anchor_rel": [round(v, 4) for v in self.anchor_rel],
            "ground_rel": round(self.ground_rel, 4),
            "offset": [round(v, 4) for v in self.offset],
            "policy": {"x": self.policy[0], "y": self.policy[1]},
            "contact_frames": self.contact_frames,
            "frame_size": list(self.uniform_size) if self.uniform_size else None,
            "before": {k: round(v, 4) for k, v in self.before.items()},
            "after": {k: round(v, 4) for k, v in self.after.items()},
            "root_motion": {k: round(v, 4) for k, v in self.root_motion.items()},
            "frames": [f.to_dict() for f in self.frames],
        }


@dataclass
class Solution:
    project: str
    canonical: Vec2 = (0.0, 0.0)
    reference: Optional[str] = None
    animations: List[AnimationSolution] = field(default_factory=list)
    options: SolveOptions = field(default_factory=SolveOptions)
    cross: Dict[str, float] = field(default_factory=dict)

    def animation(self, name: str) -> Optional[AnimationSolution]:
        for anim in self.animations:
            if anim.name == name:
                return anim
        return None

    @property
    def frame_count(self) -> int:
        return sum(a.frame_count for a in self.animations)

    def to_dict(self) -> Dict[str, object]:
        return {
            "project": self.project,
            "canonical_anchor_rel": [round(v, 4) for v in self.canonical],
            "reference_animation": self.reference,
            "options": self.options.to_dict(),
            "cross_sheet": {k: round(v, 4) for k, v in self.cross.items()},
            "animations": [a.to_dict() for a in self.animations],
        }


# ----------------------------------------------------------------- solving
def solve(
    project: Project,
    metrics: Dict[str, List[FrameMetrics]],
    options: Optional[SolveOptions] = None,
) -> Solution:
    """Compute per-frame pivot corrections for a whole character."""
    opts = (options or SolveOptions()).normalized()
    ground_anchor = is_ground_anchor(opts.anchor)
    y_estimator = opts.ground_estimator if ground_anchor else opts.center_estimator

    anims: List[AnimationSolution] = []
    for anim_input in project.animations:
        frame_metrics = metrics.get(anim_input.name) or []
        anims.append(_solve_animation(anim_input, frame_metrics, opts, y_estimator))

    canonical, reference = _canonical_anchor(anims, opts)

    for anim in anims:
        _apply_offsets(anim, canonical, opts)

    solution = Solution(
        project=project.name,
        canonical=canonical,
        reference=reference,
        animations=anims,
        options=opts,
    )
    solution.cross = _cross_sheet_stats(anims)
    return solution


def _solve_animation(
    anim_input: AnimationInput,
    frame_metrics: Sequence[FrameMetrics],
    opts: SolveOptions,
    y_estimator: str,
) -> AnimationSolution:
    anim = AnimationSolution(
        name=anim_input.name,
        fps=anim_input.fps,
        loop=anim_input.loop,
        trimmed=bool(getattr(anim_input, "trimmed", False)),
        frame_sizes=[(m.width, m.height) for m in frame_metrics],
    )
    anchor_strategy = str(anim_input.overrides.get("anchor") or opts.anchor)

    for metric in frame_metrics:
        frame = FrameSolution(index=metric.index, label=metric.source, metrics=metric)
        if metric.empty:
            frame.flags.append("empty")
        else:
            ax, ay = anchor_point(metric, anchor_strategy, opts.fixed_anchor)
            frame.anchor = (ax, ay)
            frame.anchor_rel = (ax - metric.width / 2.0, ay - metric.height / 2.0)
            if metric.clipped:
                frame.flags.append("clipped")
        anim.frames.append(frame)

    live = [f for f in anim.frames if "empty" not in f.flags]
    if not live:
        anim.before = {"hop": 0.0, "drift": 0.0}
        return anim

    xs = [f.anchor_rel[0] for f in live]
    ys = [f.anchor_rel[1] for f in live]
    grounds = [f.metrics.ground - f.metrics.height / 2.0 for f in live]

    ground_rel = stats.estimate(grounds, "contact", tolerance=opts.contact_tolerance)
    anim.ground_rel = ground_rel
    for frame in live:
        g = frame.metrics.ground - frame.metrics.height / 2.0
        frame.contact = abs(g - ground_rel) <= opts.contact_tolerance
    anim.contact_frames = sum(1 for f in live if f.contact)

    y_inliers = stats.inlier_flags(ys, opts.outlier_k)
    x_inliers = stats.inlier_flags(xs, opts.outlier_k)
    for frame, xin, yin in zip(live, x_inliers, y_inliers):
        frame.inlier = (xin, yin)
        if not (xin and yin):
            frame.flags.append("outlier")

    # Horizontal anchor: prefer frames that actually touch the ground, but
    # only when enough of them do (one contact frame proves nothing).
    grounded = [f.anchor_rel[0] for f in live if f.contact]
    min_support = max(2, int(0.2 * len(live) + 0.999))
    contact_xs = grounded if len(grounded) >= min(min_support, len(live)) else xs
    anchor_x = stats.estimate(contact_xs, opts.center_estimator, tolerance=opts.contact_tolerance, k=opts.outlier_k)
    anchor_y = stats.estimate(ys, y_estimator, tolerance=opts.contact_tolerance, k=opts.outlier_k)
    anim.anchor_rel = (anchor_x, anchor_y)

    inlier_xs = [v for v, ok in zip(xs, x_inliers) if ok] or xs
    inlier_ys = [v for v, ok in zip(ys, y_inliers) if ok] or ys
    spread_x = stats.peak_to_peak(inlier_xs)
    spread_y = stats.peak_to_peak(inlier_ys)
    total_x, mono_x = stats.monotonic_fraction(xs)
    total_y, mono_y = stats.monotonic_fraction(ys)

    anim.before = {
        "hop": stats.peak_to_peak(ys),
        "hop_inlier": spread_y,
        "drift": stats.peak_to_peak(xs),
        "drift_inlier": spread_x,
        "ground_rel": ground_rel,
        "anchor_x": anchor_x,
        "anchor_y": anchor_y,
        "ground_spread": stats.peak_to_peak(grounds),
        "contact_ratio": anim.contact_frames / len(live),
    }
    anim.root_motion = {
        "x_total": total_x,
        "x_monotonic": mono_x,
        "x_per_frame": (total_x / (len(xs) - 1)) if len(xs) > 1 else 0.0,
        "y_total": total_y,
        "y_monotonic": mono_y,
    }

    anim.policy = (
        _axis_policy("x", spread_x, opts, anim_input),
        _axis_policy("y", spread_y, opts, anim_input),
    )
    return anim


def _axis_policy(axis: str, spread: float, opts: SolveOptions, anim_input: AnimationInput) -> str:
    override = anim_input.overrides.get(f"motion_{axis}")
    if override:
        value = str(override).strip().lower()
        if value in (POLICY_PRESERVE, POLICY_FLATTEN, POLICY_OFF):
            return value
        raise ValueError(f"animation '{anim_input.name}': motion_{axis} must be preserve/flatten/off")
    if opts.axes == "none" or (opts.axes in ("x", "y") and opts.axes != axis):
        return POLICY_OFF
    if axis == "x" and opts.remove_root_motion:
        return POLICY_FLATTEN
    if opts.mode == "rigid":
        return POLICY_PRESERVE
    if opts.mode == "per-frame":
        return POLICY_FLATTEN
    return POLICY_FLATTEN if spread <= opts.jitter_tolerance else POLICY_PRESERVE


def _canonical_anchor(anims: Sequence[AnimationSolution], opts: SolveOptions) -> Tuple[Vec2, Optional[str]]:
    usable = [a for a in anims if a.frame_count and any("empty" not in f.flags for f in a.frames)]
    if opts.canonical is not None:
        return ((float(opts.canonical[0]), float(opts.canonical[1])), None)
    if not usable:
        return ((0.0, 0.0), None)
    if opts.reference_anim:
        wanted = opts.reference_anim.strip().lower()
        for anim in usable:
            if anim.name.lower() == wanted:
                return (anim.anchor_rel, anim.name)
        for anim in usable:
            if wanted in anim.name.lower():
                return (anim.anchor_rel, anim.name)
        raise ValueError(
            f"reference animation '{opts.reference_anim}' not found (have: {', '.join(a.name for a in usable)})"
        )
    # Frame-count weighted median: the canonical pivot lands on a real sheet's
    # anchor, so corrections stay on whole pixels when the sheets do.
    weights = [float(a.frame_count) for a in usable]
    cx = stats.weighted_median([a.anchor_rel[0] for a in usable], weights)
    cy = stats.weighted_median([a.anchor_rel[1] for a in usable], weights)
    return ((cx, cy), None)


def _apply_offsets(anim: AnimationSolution, canonical: Vec2, opts: SolveOptions) -> None:
    cx, cy = canonical
    ax, ay = anim.anchor_rel
    rigid = (cx - ax, cy - ay)
    policy_x, policy_y = anim.policy
    # Reported shift reflects the policy: a disabled axis never moves.
    anim.offset = (0.0 if policy_x == POLICY_OFF else rigid[0], 0.0 if policy_y == POLICY_OFF else rigid[1])

    for frame in anim.frames:
        dead = "empty" in frame.flags
        hold = dead or (bool(opts.hold_outliers) and "outlier" in frame.flags)
        if hold and not dead and POLICY_FLATTEN in (policy_x, policy_y) and "held" not in frame.flags:
            frame.flags.append("held")
        if policy_x == POLICY_OFF:
            ox = 0.0
        elif policy_x == POLICY_FLATTEN and not hold:
            ox = cx - frame.anchor_rel[0]
        else:
            ox = rigid[0]
        if policy_y == POLICY_OFF:
            oy = 0.0
        elif policy_y == POLICY_FLATTEN and not hold:
            oy = cy - frame.anchor_rel[1]
        else:
            oy = rigid[1]
        frame.offset = (ox, oy)
        frame.sprite_offset = (ox - cx, oy - cy)
        frame.aligned_rel = (frame.anchor_rel[0] + ox, frame.anchor_rel[1] + oy)

    live = [f for f in anim.frames if "empty" not in f.flags]
    if live:
        axs = [f.aligned_rel[0] for f in live]
        ays = [f.aligned_rel[1] for f in live]
        contact_ys = [f.aligned_rel[1] for f in live if f.contact] or ays
        anim.after = {
            "hop": stats.peak_to_peak(ays),
            "drift": stats.peak_to_peak(axs),
            "contact_hop": stats.peak_to_peak(contact_ys),
            "ground_rel": stats.median(contact_ys),
            "max_shift_x": max(abs(f.offset[0]) for f in anim.frames),
            "max_shift_y": max(abs(f.offset[1]) for f in anim.frames),
        }


def _cross_sheet_stats(anims: Sequence[AnimationSolution]) -> Dict[str, float]:
    usable = [a for a in anims if a.frame_count and a.before]
    if len(usable) < 1:
        return {}
    before_y = [a.before.get("ground_rel", 0.0) for a in usable]
    before_x = [a.before.get("anchor_x", 0.0) for a in usable]
    after_y = [a.after.get("ground_rel", 0.0) for a in usable if a.after]
    after_x = [stats.median([f.aligned_rel[0] for f in a.frames if "empty" not in f.flags] or [0.0]) for a in usable]
    return {
        "ground_spread_before": stats.peak_to_peak(before_y),
        "ground_spread_after": stats.peak_to_peak(after_y),
        "anchor_x_spread_before": stats.peak_to_peak(before_x),
        "anchor_x_spread_after": stats.peak_to_peak(after_x),
        "animations": float(len(usable)),
    }


# --------------------------------------------------------------- utilities
def content_union(solution: Solution, anims: Optional[Sequence[str]] = None) -> Tuple[float, float, float, float]:
    """Union of every frame's content rect, relative to the canonical pivot."""
    names = set(anims) if anims else None
    x0 = y0 = float("inf")
    x1 = y1 = float("-inf")
    for anim in solution.animations:
        if names and anim.name not in names:
            continue
        for frame in anim.frames:
            if frame.metrics.empty:
                continue
            fx0, fy0, fx1, fy1 = frame.content_rect_rel_pivot()
            x0 = min(x0, fx0)
            y0 = min(y0, fy0)
            x1 = max(x1, fx1)
            y1 = max(y1, fy1)
    if x0 == float("inf"):
        return (0.0, 0.0, 0.0, 0.0)
    return (x0, y0, x1, y1)


def pivot_relative_rect(frame: FrameSolution) -> Rect:
    """Integer content rect relative to the pivot (used for packing)."""
    x0, y0, x1, y1 = frame.content_rect_rel_pivot()
    import math

    return Rect(math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))
