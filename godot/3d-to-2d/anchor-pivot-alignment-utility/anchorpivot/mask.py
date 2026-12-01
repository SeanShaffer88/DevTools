"""Silhouette extraction and fast profile statistics.

Everything the analyser needs about a frame can be derived from two binary
masks plus their alpha-weighted row/column profiles:

``content`` mask
    ``alpha >= alpha_threshold``.  Includes soft stuff: contact shadows,
    motion blur, glow, anti-aliased rims.

``body`` (solid) mask
    ``alpha >= solid_threshold``.  This is what the ground line is measured
    from, so a soft drop-shadow rendered under the feet does not drag the
    pivot down by a few pixels (one of the classic causes of "my character
    sinks when I switch sheets").
"""

from __future__ import annotations

from dataclasses import dataclass
from operator import add
from typing import Dict, List, Optional, Sequence, Tuple


def _threshold_table(threshold: int) -> bytes:
    return bytes(1 if v >= threshold else 0 for v in range(256))


def _weight_table(threshold: int) -> bytes:
    return bytes(v if v >= threshold else 0 for v in range(256))


@dataclass
class Rect:
    x0: int
    y0: int
    x1: int  # exclusive
    y1: int  # exclusive

    @property
    def width(self) -> int:
        return max(0, self.x1 - self.x0)

    @property
    def height(self) -> int:
        return max(0, self.y1 - self.y0)

    @property
    def empty(self) -> bool:
        return self.width <= 0 or self.height <= 0

    @property
    def center(self) -> Tuple[float, float]:
        return ((self.x0 + self.x1) / 2.0, (self.y0 + self.y1) / 2.0)

    def union(self, other: "Rect") -> "Rect":
        if self.empty:
            return other
        if other.empty:
            return self
        return Rect(min(self.x0, other.x0), min(self.y0, other.y0), max(self.x1, other.x1), max(self.y1, other.y1))

    def translated(self, dx: int, dy: int) -> "Rect":
        return Rect(self.x0 + dx, self.y0 + dy, self.x1 + dx, self.y1 + dy)

    def as_tuple(self) -> Tuple[int, int, int, int]:
        return (self.x0, self.y0, self.x1, self.y1)

    def to_dict(self) -> Dict[str, int]:
        return {"x": self.x0, "y": self.y0, "w": self.width, "h": self.height}


EMPTY_RECT = Rect(0, 0, 0, 0)


@dataclass
class Component:
    """A connected blob of the silhouette."""

    label: int
    area: int
    rect: Rect


class Mask:
    """A binary silhouette with cached alpha-weighted profiles."""

    __slots__ = ("width", "height", "bits", "weights", "_row_counts", "_col_counts", "_row_weights", "_col_weights", "_bbox")

    def __init__(self, width: int, height: int, bits: bytes, weights: bytes) -> None:
        self.width = width
        self.height = height
        self.bits = bits
        self.weights = weights
        self._row_counts: Optional[List[int]] = None
        self._col_counts: Optional[List[int]] = None
        self._row_weights: Optional[List[int]] = None
        self._col_weights: Optional[List[int]] = None
        self._bbox: Optional[Rect] = None

    # ------------------------------------------------------------ factories
    @classmethod
    def from_alpha(cls, width: int, height: int, alpha: bytes, threshold: int) -> "Mask":
        threshold = max(1, min(255, int(threshold)))
        bits = alpha.translate(_threshold_table(threshold))
        weights = alpha.translate(_weight_table(threshold))
        return cls(width, height, bits, weights)

    def with_bits(self, bits: bytes) -> "Mask":
        """Return a mask restricted to ``bits`` (weights are masked too)."""
        weights = bytes(w if b else 0 for w, b in zip(self.weights, bits))
        return Mask(self.width, self.height, bits, weights)

    # ------------------------------------------------------------- profiles
    @property
    def row_counts(self) -> List[int]:
        if self._row_counts is None:
            w = self.width
            bits = self.bits
            self._row_counts = [sum(bits[y * w : (y + 1) * w]) for y in range(self.height)]
        return self._row_counts

    @property
    def row_weights(self) -> List[int]:
        if self._row_weights is None:
            w = self.width
            weights = self.weights
            self._row_weights = [sum(weights[y * w : (y + 1) * w]) for y in range(self.height)]
        return self._row_weights

    @property
    def col_counts(self) -> List[int]:
        if self._col_counts is None:
            self._col_counts = self._accumulate(self.bits)
        return self._col_counts

    @property
    def col_weights(self) -> List[int]:
        if self._col_weights is None:
            self._col_weights = self._accumulate(self.weights)
        return self._col_weights

    def _accumulate(self, plane: bytes, y0: int = 0, y1: Optional[int] = None) -> List[int]:
        w = self.width
        y1 = self.height if y1 is None else y1
        total = [0] * w
        rows = self.row_counts
        for y in range(max(0, y0), min(self.height, y1)):
            if rows[y] == 0:
                continue  # weights are zero wherever bits are zero
            total = list(map(add, total, plane[y * w : (y + 1) * w]))
        return total

    def band_col_weights(self, y0: int, y1: int) -> List[int]:
        """Alpha-weighted column profile for rows ``[y0, y1)``."""
        return self._accumulate(self.weights, y0, y1)

    # ----------------------------------------------------------- aggregates
    @property
    def area(self) -> int:
        return sum(self.row_counts)

    @property
    def weight(self) -> int:
        return sum(self.row_weights)

    @property
    def empty(self) -> bool:
        return self.area == 0

    @property
    def bbox(self) -> Rect:
        if self._bbox is None:
            rows = self.row_counts
            cols = self.col_counts
            ys = [y for y, c in enumerate(rows) if c]
            if not ys:
                self._bbox = EMPTY_RECT
            else:
                xs = [x for x, c in enumerate(cols) if c]
                self._bbox = Rect(xs[0], ys[0], xs[-1] + 1, ys[-1] + 1)
        return self._bbox

    def centroid(self) -> Tuple[float, float]:
        """Alpha-weighted centre of mass in continuous pixel coordinates."""
        total = self.weight
        if total <= 0:
            return (self.width / 2.0, self.height / 2.0)
        cols = self.col_weights
        rows = self.row_weights
        cx = sum((x + 0.5) * v for x, v in enumerate(cols) if v) / total
        cy = sum((y + 0.5) * v for y, v in enumerate(rows) if v) / total
        return (cx, cy)

    def band_centroid_x(self, y0: int, y1: int) -> Tuple[float, int, int, int]:
        """Centroid x of rows ``[y0, y1)`` plus ``(weight, x_min, x_max)``."""
        cols = self.band_col_weights(y0, y1)
        total = sum(cols)
        if total <= 0:
            bbox = self.bbox
            return (bbox.center[0], 0, bbox.x0, bbox.x1)
        cx = sum((x + 0.5) * v for x, v in enumerate(cols) if v) / total
        xs = [x for x, v in enumerate(cols) if v]
        return (cx, total, xs[0], xs[-1] + 1)

    def touches_edges(self) -> Tuple[bool, bool, bool, bool]:
        """``(left, top, right, bottom)`` — content running into the canvas."""
        if self.empty:
            return (False, False, False, False)
        b = self.bbox
        return (b.x0 <= 0, b.y0 <= 0, b.x1 >= self.width, b.y1 >= self.height)

    # ---------------------------------------------------------- components
    def runs(self) -> List[List[Tuple[int, int]]]:
        """Per-row list of ``(x_start, x_end_exclusive)`` runs of set pixels."""
        out: List[List[Tuple[int, int]]] = []
        w = self.width
        bits = self.bits
        rows = self.row_counts
        for y in range(self.height):
            row_runs: List[Tuple[int, int]] = []
            if rows[y]:
                row = bits[y * w : (y + 1) * w]
                x = 0
                while True:
                    start = row.find(1, x)
                    if start < 0:
                        break
                    end = row.find(0, start + 1)
                    if end < 0:
                        end = w
                    row_runs.append((start, end))
                    x = end
            out.append(row_runs)
        return out

    def _label_runs(self) -> Tuple[List[List[Tuple[int, int]]], List[List[int]]]:
        """Label runs with 8-connectivity; returns ``(runs, root_label_per_run)``."""
        runs = self.runs()
        parent: List[int] = [0]

        def find(a: int) -> int:
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)

        labels: List[List[int]] = []
        prev_runs: List[Tuple[int, int]] = []
        prev_labels: List[int] = []
        for row_runs in runs:
            row_labels: List[int] = []
            for start, end in row_runs:
                hit = -1
                for (pstart, pend), plabel in zip(prev_runs, prev_labels):
                    if pstart <= end and start <= pend:  # 8-connected overlap
                        if hit < 0:
                            hit = find(plabel)
                        else:
                            union(hit, plabel)
                            hit = find(hit)
                if hit < 0:
                    hit = len(parent)
                    parent.append(hit)
                row_labels.append(hit)
            labels.append(row_labels)
            prev_runs, prev_labels = row_runs, row_labels

        roots = [[find(label) for label in row_labels] for row_labels in labels]
        return runs, roots

    def components(self) -> List[Component]:
        """Connected components (8-connected) sorted by descending area."""
        runs, roots = self._label_runs()
        stats: Dict[int, Component] = {}
        for y, (row_runs, row_labels) in enumerate(zip(runs, roots)):
            for (start, end), root in zip(row_runs, row_labels):
                comp = stats.get(root)
                if comp is None:
                    stats[root] = Component(root, end - start, Rect(start, y, end, y + 1))
                else:
                    comp.area += end - start
                    comp.rect = comp.rect.union(Rect(start, y, end, y + 1))
        return sorted(stats.values(), key=lambda c: (-c.area, c.rect.y0, c.rect.x0))

    def keep_components(self, keep: Sequence[Component]) -> "Mask":
        """Return a mask containing only the components with the given labels."""
        keep_labels = {c.label for c in keep}
        if not keep_labels:
            blank = bytes(self.width * self.height)
            return Mask(self.width, self.height, blank, blank)
        runs, roots = self._label_runs()
        bits = bytearray(self.width * self.height)
        w = self.width
        src = self.bits
        for y, (row_runs, row_labels) in enumerate(zip(runs, roots)):
            base = y * w
            for (start, end), root in zip(row_runs, row_labels):
                if root in keep_labels:
                    bits[base + start : base + end] = src[base + start : base + end]
        return self.with_bits(bytes(bits))


def filter_mask(mask: Mask, *, min_area: int = 0, largest_only: bool = False) -> Tuple[Mask, List[Component]]:
    """Drop stray blobs (FX sparks, dust puffs) from a silhouette."""
    comps = mask.components()
    if not comps:
        return mask, comps
    if largest_only:
        keep = comps[:1]
    elif min_area > 0:
        keep = [c for c in comps if c.area >= min_area] or comps[:1]
    else:
        return mask, comps
    if len(keep) == len(comps):
        return mask, comps
    return mask.keep_components(keep), comps
