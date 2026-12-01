"""Anchor & Pivot Alignment Utility.

Inspect rendered 2D sprite frames (typically baked out of 3D models) and
compute or normalise feet / ground / centre pivots across every animation
frame, so characters stop hopping, sinking or drifting when Godot switches
between idle, walk and attack sheets.

Quick start
-----------
::

    from anchorpivot import discover, analyze

    project = discover(["art/hero"])
    result = analyze(project)
    print(result.solution.cross["ground_spread_before"])

or from a shell::

    anchor-pivot inspect art/hero
    anchor-pivot bake art/hero -o build/hero --emit json,tres,gd,html
"""

from .anchors import ANCHOR_CHOICES, anchor_point
from .bake import BakeOptions, bake
from .diagnostics import Issue, Thresholds, build_issues, exit_code
from .image import RGBAImage
from .layout import Layout, LayoutOptions, plan_layout
from .mask import Mask, Rect
from .measure import FrameMetrics, MeasureOptions, measure_frame
from .pipeline import AnalysisResult, analyze, measure_project
from .pngio import decode_png, encode_png, load_image, save_image
from .solver import SolveOptions, Solution, solve
from .sources import AnimationInput, ImageCache, Project, discover, load_project_config
from .version import __version__

__all__ = [
    "__version__",
    "ANCHOR_CHOICES",
    "anchor_point",
    "AnalysisResult",
    "analyze",
    "AnimationInput",
    "bake",
    "BakeOptions",
    "build_issues",
    "decode_png",
    "discover",
    "encode_png",
    "exit_code",
    "FrameMetrics",
    "ImageCache",
    "Issue",
    "Layout",
    "LayoutOptions",
    "load_image",
    "load_project_config",
    "Mask",
    "measure_frame",
    "measure_project",
    "MeasureOptions",
    "plan_layout",
    "Project",
    "Rect",
    "RGBAImage",
    "save_image",
    "solve",
    "Solution",
    "SolveOptions",
    "Thresholds",
]
