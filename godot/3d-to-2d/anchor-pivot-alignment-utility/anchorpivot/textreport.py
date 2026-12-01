"""Terminal output: tables, verdicts and colour."""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

from .diagnostics import Issue, count_by_level
from .layout import Layout
from .pipeline import AnalysisResult
from .solver import AnimationSolution, Solution

RESET = "\033[0m"
DIM = "\033[2m"
BOLD = "\033[1m"
RED = "\033[31m"
YELLOW = "\033[33m"
GREEN = "\033[32m"
CYAN = "\033[36m"
MAGENTA = "\033[35m"

_LEVEL_COLOR = {"error": RED, "warn": YELLOW, "info": CYAN}


class Style:
    """Colour helper that degrades to plain text."""

    def __init__(self, enabled: Optional[bool] = None) -> None:
        if enabled is None:
            enabled = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None and os.environ.get("TERM") != "dumb"
        self.enabled = bool(enabled)

    def __call__(self, text: str, *codes: str) -> str:
        if not self.enabled or not codes:
            return text
        return "".join(codes) + text + RESET

    def level(self, level: str, text: str) -> str:
        return self(text, _LEVEL_COLOR.get(level, ""))

    def delta(self, value: float, text: str, warn: float = 0.5, bad: float = 1.5) -> str:
        a = abs(value)
        if a >= bad:
            return self(text, RED)
        if a >= warn:
            return self(text, YELLOW)
        return self(text, GREEN)


def _fmt(value: float, digits: int = 2) -> str:
    return f"{value:+.{digits}f}"


def _plain_len(text: str) -> int:
    out, i = 0, 0
    while i < len(text):
        if text[i] == "\033":
            end = text.find("m", i)
            i = len(text) if end < 0 else end + 1
            continue
        out += 1
        i += 1
    return out


def render_table(headers: Sequence[str], rows: Sequence[Sequence[str]], aligns: Sequence[str] = (), indent: str = "  ") -> str:
    if not rows:
        return ""
    cols = len(headers)
    aligns = list(aligns) + ["r"] * (cols - len(aligns))
    widths = [_plain_len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row[:cols]):
            widths[i] = max(widths[i], _plain_len(str(cell)))

    def pad(text: str, width: int, align: str) -> str:
        gap = width - _plain_len(text)
        if gap <= 0:
            return text
        return text + " " * gap if align == "l" else " " * gap + text

    lines = [indent + "  ".join(pad(h, widths[i], aligns[i]) for i, h in enumerate(headers))]
    lines.append(indent + "  ".join("─" * widths[i] for i in range(cols)))
    for row in rows:
        lines.append(indent + "  ".join(pad(str(cell), widths[i], aligns[i]) for i, cell in enumerate(row[:cols])))
    return "\n".join(lines)


def header(result: AnalysisResult, style: Style, title: str = "") -> str:
    solution = result.solution
    anims = len(solution.animations)
    frames = solution.frame_count
    bits = [
        style(f"project {solution.project}", BOLD),
        f"{anims} animation{'s' if anims != 1 else ''}",
        f"{frames} frames",
        style(f"anchor={solution.options.anchor}", DIM),
        style(f"mode={solution.options.mode}", DIM),
    ]
    if solution.reference:
        bits.append(style(f"reference={solution.reference}", DIM))
    line = " · ".join(bits)
    return (style(title, BOLD, MAGENTA) + "\n" if title else "") + line


def animation_table(solution: Solution, layout: Layout, style: Style) -> str:
    rows: List[List[str]] = []
    cx, cy = solution.canonical
    for anim in solution.animations:
        if not anim.frame_count:
            continue
        size = anim.uniform_size
        dy = anim.before.get("ground_rel", 0.0) - cy
        dx = anim.before.get("anchor_x", 0.0) - cx
        hop = anim.before.get("hop_inlier", 0.0)
        drift = anim.before.get("drift_inlier", 0.0)
        rows.append(
            [
                anim.name,
                str(anim.frame_count),
                f"{size[0]}x{size[1]}" if size else "mixed",
                style.delta(dy, _fmt(dy)),
                style.delta(dx, _fmt(dx)),
                f"{hop:.2f}",
                f"{drift:.2f}",
                f"{anim.policy[0]}/{anim.policy[1]}",
                f"{_fmt(anim.offset[0])},{_fmt(anim.offset[1])}",
                str(anim.contact_frames),
            ]
        )
    headers = ["animation", "n", "frame", "groundΔ", "xΔ", "hop", "drift", "policy x/y", "shift", "contact"]
    return render_table(headers, rows, aligns=["l", "r", "r", "r", "r", "r", "r", "l", "r", "r"])


def summary(result: AnalysisResult, style: Style) -> str:
    solution, layout = result.solution, result.layout
    cross = solution.cross or {}
    before = cross.get("ground_spread_before", 0.0)
    after = cross.get("ground_spread_after", 0.0)
    xbefore = cross.get("anchor_x_spread_before", 0.0)
    lines: List[str] = []
    verdict = style("aligned", GREEN) if before <= 0.5 else style(f"{before:.2f} px apart", YELLOW if before < 1.5 else RED)
    lines.append(
        f"  sheets agree on the ground line: {verdict}"
        + (f"  →  {after:.2f} px after alignment" if before > 0.5 else "")
    )
    if xbefore > 0.5:
        lines.append(f"  horizontal anchors differ by {style(f'{xbefore:.2f} px', YELLOW)} before alignment")
    pivot = layout.pivot
    centered = abs(pivot[0] - layout.width / 2.0) < 1e-6 and abs(pivot[1] - layout.height / 2.0) < 1e-6
    note = "centred — Godot default (centered = true, offset = 0)" if centered else "use Sprite2D.offset = -pivot"
    lines.append(f"  output canvas {style(f'{layout.width}x{layout.height}', BOLD)}, pivot at ({pivot[0]:g}, {pivot[1]:g}) · {note}")
    if layout.max_subpixel > 0.001:
        lines.append(f"  largest sub-pixel remainder: {layout.max_subpixel:.3f} px (kept in the manifest)")
    clipped = layout.clipped_frames
    if clipped:
        lines.append(style(f"  {len(clipped)} frame(s) would be clipped by the chosen canvas", RED))
    return "\n".join(lines)


def issues_block(issues: Sequence[Issue], style: Style, *, limit: int = 40, min_level: str = "info") -> str:
    from .diagnostics import filter_issues

    shown = filter_issues(issues, min_level)
    if not shown:
        return "  " + style("no findings", GREEN)
    counts = count_by_level(issues)
    lines = [
        "  "
        + style(f"{counts['error']} error", RED if counts["error"] else DIM)
        + " · "
        + style(f"{counts['warn']} warn", YELLOW if counts["warn"] else DIM)
        + " · "
        + style(f"{counts['info']} info", CYAN if counts["info"] else DIM)
    ]
    for issue in shown[:limit]:
        tag = style(f"{issue.level:>5}", _LEVEL_COLOR.get(issue.level, ""))
        lines.append(f"  {tag}  {style(issue.scope, DIM)}  {issue.message}")
        if issue.hint:
            lines.append(f"         {style('↳ ' + issue.hint, DIM)}")
    if len(shown) > limit:
        lines.append(style(f"  … and {len(shown) - limit} more (see the JSON manifest or the HTML report)", DIM))
    return "\n".join(lines)


def frame_table(anim: AnimationSolution, style: Style, layout: Optional[Layout] = None) -> str:
    rows: List[List[str]] = []
    for frame in anim.frames:
        metrics = frame.metrics
        place = layout.placements.get((anim.name, frame.index)) if layout else None
        rows.append(
            [
                str(frame.index),
                frame.label,
                f"{metrics.content.width}x{metrics.content.height}",
                f"{metrics.ground:.2f}",
                f"{metrics.foot_x:.2f}",
                f"{frame.anchor_rel[0]:+.2f},{frame.anchor_rel[1]:+.2f}",
                f"{frame.offset[0]:+.2f},{frame.offset[1]:+.2f}",
                f"{place.dx:+d},{place.dy:+d}" if place else "-",
                "yes" if frame.contact else "-",
                " ".join(frame.flags) or "-",
            ]
        )
    headers = ["#", "source", "content", "ground", "foot x", "anchor rel", "offset", "paste", "contact", "flags"]
    return render_table(headers, rows, aligns=["r", "l", "r", "r", "r", "r", "r", "r", "c", "l"])


def written_files(files: Sequence, style: Style, root=None, verb: str = "wrote") -> str:
    if not files:
        return ""
    lines = []
    for path in files:
        try:
            shown = path.relative_to(root) if root else path
        except (ValueError, AttributeError):
            shown = path
        lines.append(f"  {style(verb, GREEN)} {shown}")
    return "\n".join(lines)
