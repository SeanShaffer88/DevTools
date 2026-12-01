"""Tiny robust-statistics helpers (no numpy required)."""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Tuple

MAD_TO_SIGMA = 1.4826


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def median(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    data = sorted(values)
    n = len(data)
    mid = n // 2
    if n % 2:
        return float(data[mid])
    return (data[mid - 1] + data[mid]) / 2.0


def percentile(values: Sequence[float], pct: float) -> float:
    """Linear-interpolated percentile (``pct`` in 0..100)."""
    if not values:
        return 0.0
    data = sorted(values)
    if len(data) == 1:
        return float(data[0])
    pos = (len(data) - 1) * max(0.0, min(100.0, pct)) / 100.0
    low = int(pos)
    high = min(low + 1, len(data) - 1)
    frac = pos - low
    return data[low] * (1.0 - frac) + data[high] * frac


def mad(values: Sequence[float], center: float = None) -> float:
    """Median absolute deviation."""
    if not values:
        return 0.0
    c = median(values) if center is None else center
    return median([abs(v - c) for v in values])


def peak_to_peak(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    return max(values) - min(values)


def stdev(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return (sum((v - m) ** 2 for v in values) / (len(values) - 1)) ** 0.5


def inlier_flags(values: Sequence[float], k: float = 3.0, floor: float = 0.75) -> List[bool]:
    """Flag values within ``k`` robust sigmas of the median.

    ``floor`` keeps sub-pixel noise from making every frame an "outlier" when
    the data is nearly constant (a perfectly aligned sheet has MAD == 0).
    """
    if not values:
        return []
    c = median(values)
    scale = max(mad(values, c) * MAD_TO_SIGMA, floor)
    limit = k * scale
    return [abs(v - c) <= limit for v in values]


def robust_center(values: Sequence[float], k: float = 3.0, floor: float = 0.75) -> float:
    """Median of the inliers."""
    if not values:
        return 0.0
    flags = inlier_flags(values, k, floor)
    kept = [v for v, ok in zip(values, flags) if ok]
    return median(kept or list(values))


def contact_level(values: Sequence[float], tolerance: float = 1.5, min_support_ratio: float = 0.2) -> float:
    """Estimate "the floor" from a set of per-frame ground lines.

    The *deepest* frames define the floor - a jump, a crouch or an attack only
    ever leaves it - but a single stray frame (a dust spark under the feet, a
    cape tip) must not define it either.  So we walk the candidate levels from
    the deepest upwards and keep the first one that several frames agree on.
    """
    import math

    data = list(values)
    if not data:
        return 0.0
    if len(data) <= 2:
        return float(max(data))
    min_support = max(2, int(math.ceil(min_support_ratio * len(data))))
    for level in sorted(data, reverse=True):
        cluster = [v for v in data if abs(v - level) <= tolerance]
        if len(cluster) >= min_support:
            return median(cluster)
    return median(data)


def weighted_median(values: Sequence[float], weights: Optional[Sequence[float]] = None) -> float:
    """Weighted median that always returns one of the input values.

    Used to pick the canonical anchor: landing on a real sheet's anchor keeps
    corrections at whole pixels instead of inventing a half-pixel target.
    """
    data = list(values)
    if not data:
        return 0.0
    w = list(weights) if weights else [1.0] * len(data)
    pairs = sorted(zip(data, w), key=lambda p: p[0])
    total = sum(weight for _v, weight in pairs)
    if total <= 0:
        return median(data)
    running = 0.0
    for value, weight in pairs:
        running += weight
        if running >= total / 2.0:
            return float(value)
    return float(pairs[-1][0])


def estimate(values: Sequence[float], estimator: str, *, tolerance: float = 1.5, k: float = 3.0) -> float:
    """Resolve an estimator name to a single value."""
    if not values:
        return 0.0
    name = (estimator or "median").strip().lower()
    if name == "contact":
        return contact_level(values, tolerance)
    if name == "median":
        return median(values)
    if name == "robust":
        return robust_center(values, k)
    if name == "mean":
        return mean(values)
    if name == "min":
        return float(min(values))
    if name == "max":
        return float(max(values))
    if name.startswith("p"):
        try:
            return percentile(values, float(name[1:]))
        except ValueError:
            pass
    raise ValueError(f"unknown estimator '{estimator}'")


def monotonic_fraction(values: Sequence[float], eps: float = 1e-6) -> Tuple[float, float]:
    """Return ``(signed_total, fraction_of_steps_sharing_the_dominant_sign)``.

    Used to tell *root motion* (steady travel in one direction) apart from
    jitter (random wobble) in an animation's anchor track.
    """
    if len(values) < 2:
        return (0.0, 0.0)
    deltas = [b - a for a, b in zip(values, values[1:])]
    pos = sum(1 for d in deltas if d > eps)
    neg = sum(1 for d in deltas if d < -eps)
    moving = pos + neg
    if moving == 0:
        return (0.0, 0.0)
    return (values[-1] - values[0], max(pos, neg) / moving)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def round_half_up(value: float) -> int:
    """Deterministic rounding (no banker's rounding) for pixel offsets."""
    import math

    return int(math.floor(value + 0.5))


def summarize(values: Iterable[float]) -> dict:
    data = list(values)
    if not data:
        return {"count": 0}
    return {
        "count": len(data),
        "min": round(min(data), 4),
        "max": round(max(data), 4),
        "mean": round(mean(data), 4),
        "median": round(median(data), 4),
        "p2p": round(peak_to_peak(data), 4),
        "stdev": round(stdev(data), 4),
    }
