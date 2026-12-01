"""The measure → solve → plan → report pipeline, in one call."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .diagnostics import Issue, Thresholds, build_issues
from .layout import Layout, LayoutOptions, plan_layout
from .measure import FrameMetrics, MeasureOptions, measure_frame
from .solver import SolveOptions, Solution, solve
from .sources import ImageCache, Project


@dataclass
class AnalysisResult:
    project: Project
    metrics: Dict[str, List[FrameMetrics]]
    solution: Solution
    layout: Layout
    issues: List[Issue] = field(default_factory=list)
    cache: ImageCache = field(default_factory=ImageCache)

    @property
    def frame_count(self) -> int:
        return sum(len(v) for v in self.metrics.values())


def measure_project(
    project: Project,
    options: Optional[MeasureOptions] = None,
    cache: Optional[ImageCache] = None,
) -> Dict[str, List[FrameMetrics]]:
    """Measure every frame of every animation."""
    opts = options or MeasureOptions()
    cache = cache or ImageCache()
    out: Dict[str, List[FrameMetrics]] = {}
    for anim in project.animations:
        frames: List[FrameMetrics] = []
        for ref in anim.frames:
            image = ref.load(cache)
            frames.append(measure_frame(image, opts, index=ref.index, source=ref.label))
        out[anim.name] = frames
    return out


def analyze(
    project: Project,
    *,
    measure_options: Optional[MeasureOptions] = None,
    solve_options: Optional[SolveOptions] = None,
    layout_options: Optional[LayoutOptions] = None,
    thresholds: Optional[Thresholds] = None,
    cache: Optional[ImageCache] = None,
) -> AnalysisResult:
    """Run the full read-only analysis (no files are written)."""
    cache = cache or ImageCache()
    metrics = measure_project(project, measure_options, cache)
    solution = solve(project, metrics, solve_options)
    layout = plan_layout(solution, layout_options)
    issues = build_issues(solution, thresholds)
    return AnalysisResult(
        project=project,
        metrics=metrics,
        solution=solution,
        layout=layout,
        issues=issues,
        cache=cache,
    )
