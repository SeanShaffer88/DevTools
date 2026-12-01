"""Output canvas planning: where does every frame land once it is aligned?

Two things matter for Godot:

1. **Every sheet of a character must share one canvas and one pivot position
   inside it.**  Then any node setting (centred or not) keeps idle, walk and
   attack agreeing with each other - that is what stops the hopping.
2. **The canvas should not be twice as big as it needs to be.**  A feet pivot
   sits at the bottom of the art, so forcing it to the canvas centre doubles
   the texture height.  ``--pivot-at content`` (the default) keeps the canvas
   tight and reports the exact ``offset`` to use; ``--pivot-at center`` trades
   memory for a literally zero-configuration drop-in.

The planner also picks the *sub-pixel* position of the pivot so that the
integer paste offsets land as close as possible to the ideal continuous ones.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .solver import FrameSolution, Solution, content_union

Vec2 = Tuple[float, float]

PIVOT_CHOICES = ("center", "content")


@dataclass
class LayoutOptions:
    #: ``auto`` (fit all aligned content), ``source`` (keep the input canvas) or ``WxH``.
    canvas: str = "auto"
    #: ``content`` = smallest canvas that fits every aligned frame (default),
    #: ``center`` = pivot forced to the exact canvas centre.
    pivot_at: str = "content"
    padding: int = 0
    #: Round the canvas up to even dimensions.
    even_canvas: bool = False
    #: Nudge the pivot inside the pixel grid to minimise rounding error.
    optimize_subpixel: bool = True

    def parsed_canvas(self) -> Optional[Tuple[int, int]]:
        value = (self.canvas or "auto").strip().lower()
        if value in ("auto", "source"):
            return None
        for sep in ("x", ",", ":"):
            if sep in value:
                w, _, h = value.partition(sep)
                return (int(w), int(h))
        raise ValueError(f"--canvas expects 'auto', 'source' or WxH (got '{self.canvas}')")

    def to_dict(self) -> Dict[str, object]:
        return dict(self.__dict__)


@dataclass
class Placement:
    """Where one source frame is pasted into its output canvas."""

    anim: str
    index: int
    dx: int
    dy: int
    residual: Vec2 = (0.0, 0.0)
    clipped: bool = False
    canvas: Tuple[int, int] = (0, 0)
    pivot: Vec2 = (0.0, 0.0)

    def to_dict(self) -> Dict[str, object]:
        return {
            "anim": self.anim,
            "index": self.index,
            "offset": [self.dx, self.dy],
            "subpixel": [round(v, 4) for v in self.residual],
            "clipped": self.clipped,
        }


@dataclass
class Layout:
    width: int
    height: int
    pivot: Vec2
    mode: str = "auto"
    placements: Dict[Tuple[str, int], Placement] = field(default_factory=dict)
    per_anim_canvas: Dict[str, Tuple[int, int]] = field(default_factory=dict)
    per_anim_pivot: Dict[str, Vec2] = field(default_factory=dict)
    content_union: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)

    def canvas_for(self, anim: str) -> Tuple[int, int]:
        return self.per_anim_canvas.get(anim, (self.width, self.height))

    def pivot_for(self, anim: str) -> Vec2:
        return self.per_anim_pivot.get(anim, self.pivot)

    def placement(self, anim: str, index: int) -> Placement:
        return self.placements[(anim, index)]

    @property
    def uniform(self) -> bool:
        return len(set(self.per_anim_canvas.values())) <= 1

    @property
    def centered(self) -> bool:
        """True when the pivot sits exactly at the canvas centre."""
        return abs(self.pivot[0] - self.width / 2.0) < 1e-6 and abs(self.pivot[1] - self.height / 2.0) < 1e-6

    @property
    def node_offset(self) -> Vec2:
        """``Sprite2D.offset`` to use with ``centered = true``."""
        return (self.width / 2.0 - self.pivot[0], self.height / 2.0 - self.pivot[1])

    @property
    def max_subpixel(self) -> float:
        if not self.placements:
            return 0.0
        return max(max(abs(p.residual[0]), abs(p.residual[1])) for p in self.placements.values())

    @property
    def clipped_frames(self) -> List[Placement]:
        return [p for p in self.placements.values() if p.clipped]

    def to_dict(self) -> Dict[str, object]:
        return {
            "mode": self.mode,
            "canvas": [self.width, self.height],
            "pivot": [round(v, 4) for v in self.pivot],
            "centered": self.centered,
            "node_offset": [round(v, 4) for v in self.node_offset],
            "uniform": self.uniform,
            "content_union": [round(v, 4) for v in self.content_union],
            "max_subpixel": round(self.max_subpixel, 4),
            "per_animation": {
                name: {"canvas": list(size), "pivot": [round(v, 4) for v in self.per_anim_pivot.get(name, self.pivot)]}
                for name, size in self.per_anim_canvas.items()
            },
        }


# ------------------------------------------------------------------ planner
def plan_layout(solution: Solution, options: Optional[LayoutOptions] = None) -> Layout:
    """Work out the output canvas, the pivot inside it and every paste offset."""
    opts = options or LayoutOptions()
    pad = max(0, int(opts.padding))
    explicit = opts.parsed_canvas()
    raw_canvas = (opts.canvas or "auto").strip().lower()
    mode = "source" if raw_canvas == "source" else ("fixed" if explicit else "auto")
    union = content_union(solution)

    frames: List[Tuple[str, FrameSolution]] = [
        (anim.name, frame) for anim in solution.animations for frame in anim.frames
    ]

    if mode == "source":
        layout = Layout(width=0, height=0, pivot=(0.0, 0.0), mode=mode, content_union=union)
        for anim in solution.animations:
            size = anim.uniform_size or _max_frame_size(anim.frames)
            anim_pivot = (size[0] / 2.0 + solution.canonical[0], size[1] / 2.0 + solution.canonical[1])
            layout.per_anim_canvas[anim.name] = size
            layout.per_anim_pivot[anim.name] = anim_pivot
            for frame in anim.frames:
                layout.placements[(anim.name, frame.index)] = _place(frame, anim.name, size, anim_pivot)
        sizes = list(layout.per_anim_canvas.values())
        layout.width, layout.height = max(sizes, key=lambda s: s[0] * s[1]) if sizes else (0, 0)
        layout.pivot = (layout.width / 2.0 + solution.canonical[0], layout.height / 2.0 + solution.canonical[1])
        return layout

    # Continuous paste position of each frame is ``base + pivot``.
    bases = {
        (name, frame.index): (
            frame.sprite_offset[0] - frame.metrics.width / 2.0,
            frame.sprite_offset[1] - frame.metrics.height / 2.0,
        )
        for name, frame in frames
    }

    if mode == "fixed":
        width, height = explicit  # type: ignore[misc]
        pivot = (width / 2.0, height / 2.0) if opts.pivot_at == "center" else _content_pivot(solution, frames, bases, pad, opts)
    elif opts.pivot_at == "center":
        half_w = max(abs(union[0]), abs(union[2])) + pad
        half_h = max(abs(union[1]), abs(union[3])) + pad
        width = max(2, int(math.ceil(half_w)) * 2)
        height = max(2, int(math.ceil(half_h)) * 2)
        pivot = (width / 2.0, height / 2.0)
    else:
        pivot = _content_pivot(solution, frames, bases, pad, opts)
        width, height = _content_size(solution, frames, bases, pivot, pad, opts)
        if opts.even_canvas:
            extra_w, extra_h = width % 2, height % 2
            width += extra_w
            height += extra_h

    layout = Layout(width=width, height=height, pivot=pivot, mode=mode, content_union=union)
    for anim in solution.animations:
        layout.per_anim_canvas[anim.name] = (width, height)
        layout.per_anim_pivot[anim.name] = pivot
        for frame in anim.frames:
            layout.placements[(anim.name, frame.index)] = _place(frame, anim.name, (width, height), pivot)
    return layout


def _content_pivot(solution: Solution, frames, bases, pad: int, opts: LayoutOptions) -> Vec2:
    """Pivot position that makes the canvas tight (and rounding cheap)."""
    live = [(name, f) for name, f in frames if not f.metrics.empty]
    if not live:
        return (float(pad), float(pad))
    shift_x = _subpixel_shift([bases[(n, f.index)][0] for n, f in live]) if opts.optimize_subpixel else 0.0
    shift_y = _subpixel_shift([bases[(n, f.index)][1] for n, f in live]) if opts.optimize_subpixel else 0.0
    # Place the content so its left/top edge sits at ``pad``.
    min_x = min(f.metrics.content.x0 + _round(bases[(n, f.index)][0] + shift_x) for n, f in live)
    min_y = min(f.metrics.content.y0 + _round(bases[(n, f.index)][1] + shift_y) for n, f in live)
    return (shift_x + pad - min_x, shift_y + pad - min_y)


def _content_size(solution: Solution, frames, bases, pivot: Vec2, pad: int, opts: LayoutOptions) -> Tuple[int, int]:
    live = [(name, f) for name, f in frames if not f.metrics.empty]
    if not live:
        return (max(1, 2 * pad), max(1, 2 * pad))
    max_x = max(f.metrics.content.x1 + _round(bases[(n, f.index)][0] + pivot[0]) for n, f in live)
    max_y = max(f.metrics.content.y1 + _round(bases[(n, f.index)][1] + pivot[1]) for n, f in live)
    return (max(1, int(max_x) + pad), max(1, int(max_y) + pad))


def _subpixel_shift(values: Sequence[float], limit: int = 128) -> float:
    """Pick a fractional pivot offset that keeps rounding *consistent*.

    What hurts alignment is not the rounding itself - every frame shifting by
    the same 0.4 px is invisible - it is frames landing on different sides of
    the ``.5`` boundary: one rounds up, the next rounds down and the character
    hops by a whole pixel.  So the objective is the *spread* of the residuals,
    with ties broken towards an integer pivot.
    """
    if not values:
        return 0.0
    fracs = [v - math.floor(v) for v in values]
    candidates = sorted({0.0} | {round(-f, 6) for f in fracs} | {round(0.5 - f, 6) for f in fracs})
    candidates = [c for c in candidates if -0.5 < c <= 0.5]
    if len(candidates) > limit:
        candidates = candidates[:: max(1, len(candidates) // limit)]
    best, best_score = 0.0, None
    for cand in candidates:
        residuals = [(v + cand) - _round(v + cand) for v in values]
        spread = max(residuals) - min(residuals)
        worst = max(abs(r) for r in residuals)
        score = (round(spread, 6), round(worst, 6), abs(cand))
        if best_score is None or score < best_score:
            best, best_score = cand, score
    return best


def _round(value: float) -> int:
    return int(math.floor(value + 0.5))


def _max_frame_size(frames: List[FrameSolution]) -> Tuple[int, int]:
    if not frames:
        return (1, 1)
    return (max(f.metrics.width for f in frames), max(f.metrics.height for f in frames))


def _place(frame: FrameSolution, anim: str, canvas: Tuple[int, int], pivot: Vec2) -> Placement:
    cx, cy = frame.center
    place_x = frame.sprite_offset[0] + pivot[0] - cx
    place_y = frame.sprite_offset[1] + pivot[1] - cy
    dx = _round(place_x)
    dy = _round(place_y)
    residual = (place_x - dx, place_y - dy)
    rect = frame.metrics.content
    clipped = False
    if not frame.metrics.empty:
        clipped = (rect.x0 + dx < 0) or (rect.y0 + dy < 0) or (rect.x1 + dx > canvas[0]) or (rect.y1 + dy > canvas[1])
    return Placement(anim=anim, index=frame.index, dx=dx, dy=dy, residual=residual, clipped=clipped, canvas=canvas, pivot=pivot)
