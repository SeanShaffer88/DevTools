"""Turn a solve into human-readable problems (and a CI exit code)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence

if TYPE_CHECKING:  # pragma: no cover
    from .solver import Solution

LEVELS = ("info", "warn", "error")
_LEVEL_RANK = {name: i for i, name in enumerate(LEVELS)}


@dataclass
class Issue:
    code: str
    level: str
    scope: str
    message: str
    value: Optional[float] = None
    threshold: Optional[float] = None
    hint: str = ""

    def to_dict(self) -> Dict[str, object]:
        data: Dict[str, object] = {
            "code": self.code,
            "level": self.level,
            "scope": self.scope,
            "message": self.message,
        }
        if self.value is not None:
            data["value"] = round(float(self.value), 4)
        if self.threshold is not None:
            data["threshold"] = round(float(self.threshold), 4)
        if self.hint:
            data["hint"] = self.hint
        return data


@dataclass
class Thresholds:
    """Tolerances, in pixels, used by ``inspect``/``doctor``."""

    #: Cross-sheet ground line disagreement (the "hop between sheets" bug).
    max_sheet_offset: float = 0.5
    #: Vertical wobble inside one animation that is not intentional motion.
    max_hop: float = 0.75
    #: Horizontal wobble inside one animation.
    max_drift: float = 0.75
    #: Travel over an animation that looks like baked-in root motion.
    max_root_motion: float = 1.5
    #: Fraction of frames that must touch the ground before we trust the floor.
    min_contact_ratio: float = 0.25
    #: Promote warnings to errors (``doctor --strict``).
    strict: bool = False

    def to_dict(self) -> Dict[str, float]:
        return {k: v for k, v in self.__dict__.items()}


def _fmt(value: float) -> str:
    return f"{value:+.2f}" if value else "0.00"


def build_issues(solution: "Solution", thresholds: Optional[Thresholds] = None) -> List[Issue]:
    """Inspect a solved project and describe everything that looks wrong."""
    th = thresholds or Thresholds()
    issues: List[Issue] = []
    warn = "error" if th.strict else "warn"

    usable = [a for a in solution.animations if a.frame_count and a.before]

    # ------------------------------------------------------------ project
    cross = solution.cross or {}
    spread = cross.get("ground_spread_before", 0.0)
    if len(usable) > 1 and spread > th.max_sheet_offset:
        lowest = max(usable, key=lambda a: a.before.get("ground_rel", 0.0))
        highest = min(usable, key=lambda a: a.before.get("ground_rel", 0.0))
        issues.append(
            Issue(
                code="project.sheet_ground_mismatch",
                level=warn,
                scope="project",
                message=(
                    f"ground lines disagree by {spread:.2f} px across sheets "
                    f"('{lowest.name}' sits lowest, '{highest.name}' highest) - "
                    "the character hops/sinks when switching animations"
                ),
                value=spread,
                threshold=th.max_sheet_offset,
                hint="this is exactly what `anchor-pivot bake` (or the emitted pivot offsets) fixes",
            )
        )
    spread_x = cross.get("anchor_x_spread_before", 0.0)
    if len(usable) > 1 and spread_x > th.max_sheet_offset:
        issues.append(
            Issue(
                code="project.sheet_x_mismatch",
                level=warn,
                scope="project",
                message=f"horizontal anchors disagree by {spread_x:.2f} px across sheets - the character slides on animation change",
                value=spread_x,
                threshold=th.max_sheet_offset,
            )
        )

    sizes = {a.uniform_size for a in usable if a.uniform_size}
    if len(sizes) > 1:
        pretty = ", ".join(f"{w}x{h}" for w, h in sorted(s for s in sizes if s))
        issues.append(
            Issue(
                code="project.canvas_sizes_differ",
                level="info",
                scope="project",
                message=f"sheets use different frame sizes ({pretty}); pivots are solved relative to each frame's centre",
            )
        )

    residual = cross.get("ground_spread_after", 0.0)
    if len(usable) > 1 and residual > 0.51:
        issues.append(
            Issue(
                code="project.residual_after_align",
                level="info",
                scope="project",
                message=f"{residual:.2f} px of ground difference remains after alignment (intentional motion preserved in rigid mode)",
                value=residual,
            )
        )

    # ---------------------------------------------------------- animations
    canonical_y = solution.canonical[1]
    canonical_x = solution.canonical[0]
    for anim in usable:
        scope = f"animation:{anim.name}"
        delta_y = anim.before.get("ground_rel", 0.0) - canonical_y
        if abs(delta_y) > th.max_sheet_offset:
            word = "sinks" if delta_y > 0 else "floats"
            issues.append(
                Issue(
                    code="animation.sheet_offset",
                    level=warn,
                    scope=scope,
                    message=(
                        f"'{anim.name}' {word} {abs(delta_y):.2f} px vs the canonical ground line "
                        f"(fix applied: {_fmt(-delta_y)} px on y)"
                    ),
                    value=delta_y,
                    threshold=th.max_sheet_offset,
                )
            )
        delta_x = anim.before.get("anchor_x", 0.0) - canonical_x
        if abs(delta_x) > th.max_sheet_offset:
            issues.append(
                Issue(
                    code="animation.sheet_offset_x",
                    level=warn,
                    scope=scope,
                    message=f"'{anim.name}' is {abs(delta_x):.2f} px off-centre horizontally (fix applied: {_fmt(-delta_x)} px on x)",
                    value=delta_x,
                    threshold=th.max_sheet_offset,
                )
            )

        hop = anim.before.get("hop_inlier", 0.0)
        if hop > th.max_hop:
            level = "info" if anim.policy[1] == "preserve" else warn
            kind = "intentional vertical motion (preserved)" if anim.policy[1] == "preserve" else "vertical jitter (flattened)"
            issues.append(
                Issue(
                    code="animation.hop",
                    level=level,
                    scope=scope,
                    message=f"'{anim.name}' moves {hop:.2f} px vertically across its frames - treated as {kind}",
                    value=hop,
                    threshold=th.max_hop,
                )
            )
        drift = anim.before.get("drift_inlier", 0.0)
        if drift > th.max_drift:
            level = "info" if anim.policy[0] == "preserve" else warn
            kind = "intentional horizontal motion (preserved)" if anim.policy[0] == "preserve" else "horizontal jitter (flattened)"
            issues.append(
                Issue(
                    code="animation.drift",
                    level=level,
                    scope=scope,
                    message=f"'{anim.name}' moves {drift:.2f} px horizontally across its frames - treated as {kind}",
                    value=drift,
                    threshold=th.max_drift,
                )
            )

        root = anim.root_motion or {}
        total = root.get("x_total", 0.0)
        if abs(total) > th.max_root_motion and root.get("x_monotonic", 0.0) >= 0.7:
            issues.append(
                Issue(
                    code="animation.root_motion",
                    level="info",
                    scope=scope,
                    message=(
                        f"'{anim.name}' travels {total:+.2f} px ({root.get('x_per_frame', 0.0):+.2f} px/frame) - "
                        "looks like baked-in root motion"
                    ),
                    value=total,
                    threshold=th.max_root_motion,
                    hint="pass --remove-root-motion to pin it in place (and drive the movement from code instead)",
                )
            )

        ratio = anim.before.get("contact_ratio", 1.0)
        if ratio < th.min_contact_ratio:
            issues.append(
                Issue(
                    code="animation.few_ground_contacts",
                    level="info",
                    scope=scope,
                    message=f"only {ratio * 100:.0f}% of '{anim.name}' frames touch its ground line - the floor estimate is less certain",
                    value=ratio,
                    threshold=th.min_contact_ratio,
                )
            )

        if anim.uniform_size is None:
            issues.append(
                Issue(
                    code="animation.frame_sizes_differ",
                    level="info",
                    scope=scope,
                    message=f"'{anim.name}' mixes frame sizes - each frame is solved against its own centre",
                )
            )

        # ------------------------------------------------------------ frames
        for frame in anim.frames:
            fscope = f"frame:{anim.name}#{frame.index}"
            if "empty" in frame.flags:
                issues.append(
                    Issue(
                        code="frame.empty",
                        level="info",
                        scope=fscope,
                        message=f"{frame.label} is fully transparent - it inherits the animation offset",
                    )
                )
                continue
            if "clipped" in frame.flags:
                sides = [n for n, hit in zip(("left", "top", "right", "bottom"), frame.metrics.touches) if hit]
                if anim.trimmed:
                    # Already baked by this tool: cells are trimmed to the art
                    # on purpose, so touching an edge is expected, not a crop.
                    issues.append(
                        Issue(
                            code="frame.touches_canvas_edge",
                            level="info",
                            scope=fscope,
                            message=f"{frame.label} fills the {'/'.join(sides)} cell edge (expected - these sheets are trimmed)",
                        )
                    )
                else:
                    issues.append(
                        Issue(
                            code="frame.touches_canvas_edge",
                            level=warn,
                            scope=fscope,
                            message=f"{frame.label} touches the {'/'.join(sides)} canvas edge - the render may be cropped",
                            hint="re-render with more padding, or the measured silhouette (and pivot) will be wrong",
                        )
                    )
            if "outlier" in frame.flags:
                dy = frame.anchor_rel[1] - anim.anchor_rel[1]
                dx = frame.anchor_rel[0] - anim.anchor_rel[0]
                held = "held" in frame.flags
                tail = (
                    " - kept on the animation-wide shift instead of being pinned to it"
                    if held
                    else " - pinned individually (--flatten-outliers)"
                )
                issues.append(
                    Issue(
                        code="frame.anchor_outlier",
                        level="info",
                        scope=fscope,
                        message=f"{frame.label} anchor is {dx:+.2f},{dy:+.2f} px off the animation anchor" + tail,
                        value=max(abs(dx), abs(dy)),
                        hint="stray FX below the feet? try --largest-blob or --min-blob-area" if dy > 1.0 else "",
                    )
                )
            if frame.metrics.components > 1:
                issues.append(
                    Issue(
                        code="frame.multiple_blobs",
                        level="info",
                        scope=fscope,
                        message=f"{frame.label} has {frame.metrics.components} disconnected blobs (FX, dust, weapon trail?)",
                        value=float(frame.metrics.components),
                        hint="--largest-blob or --min-blob-area keeps stray pixels out of the pivot maths",
                    )
                )
    return issues


def worst_level(issues: Sequence[Issue]) -> str:
    worst = "info"
    for issue in issues:
        if _LEVEL_RANK[issue.level] > _LEVEL_RANK[worst]:
            worst = issue.level
    return worst


def exit_code(issues: Sequence[Issue], *, fail_on: str = "warn") -> int:
    limit = _LEVEL_RANK.get(fail_on, 1)
    for issue in issues:
        if _LEVEL_RANK[issue.level] >= limit:
            return 1
    return 0


def count_by_level(issues: Sequence[Issue]) -> Dict[str, int]:
    counts = {level: 0 for level in LEVELS}
    for issue in issues:
        counts[issue.level] += 1
    return counts


def filter_issues(issues: Sequence[Issue], min_level: str = "info") -> List[Issue]:
    limit = _LEVEL_RANK.get(min_level, 0)
    return [i for i in issues if _LEVEL_RANK[i.level] >= limit]
