"""Command line interface for the Anchor & Pivot Alignment Utility."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from . import textreport
from .anchors import ANCHOR_CHOICES, ANCHOR_HELP
from .bake import BakeOptions, SHEET_LAYOUTS, bake
from .diagnostics import Thresholds, count_by_level, exit_code, filter_issues
from .exporters import write_gdscript, write_godot_addon, write_html_report, write_manifest, write_sprite_frames
from .exporters.json_manifest import build_manifest
from .exporters.godot_tres import sanity_check_margins
from .layout import LayoutOptions
from .measure import MeasureOptions
from .pipeline import analyze
from .pngio import HAVE_PILLOW
from .solver import SolveOptions
from .sources import CONFIG_TEMPLATE, ImageCache, Project, SourceError, discover, load_project_config
from .version import __version__

EMIT_CHOICES = ("json", "tres", "gd", "html", "addon", "frames", "sheets", "all", "none")
DEFAULT_EMIT_ALIGN = "json,gd,html"
DEFAULT_EMIT_BAKE = "sheets,json,tres,gd,html"


# ------------------------------------------------------------------ parsing
def _pair(text: str, name: str) -> Tuple[int, int]:
    for sep in ("x", ",", ":", "X"):
        if sep in text:
            a, _, b = text.partition(sep)
            try:
                return (int(a), int(b))
            except ValueError:
                break
    raise argparse.ArgumentTypeError(f"{name} expects WxH (e.g. 64x64), got '{text}'")


def _size(text: str) -> Tuple[int, int]:
    return _pair(text, "--frame-size")


def _grid(text: str) -> Tuple[int, int]:
    return _pair(text, "--grid")


def _point(text: str) -> Tuple[float, float]:
    for sep in (",", "x", ":"):
        if sep in text:
            a, _, b = text.partition(sep)
            try:
                return (float(a), float(b))
            except ValueError:
                break
    raise argparse.ArgumentTypeError(f"expected X,Y (e.g. 32,63.5), got '{text}'")


def _emit_set(text: str) -> List[str]:
    items = [p.strip().lower() for p in (text or "").split(",") if p.strip()]
    for item in items:
        if item not in EMIT_CHOICES:
            raise argparse.ArgumentTypeError(f"unknown --emit value '{item}' (choices: {', '.join(EMIT_CHOICES)})")
    if "all" in items:
        return ["json", "tres", "gd", "html", "addon", "frames", "sheets"]
    if "none" in items:
        return []
    return items


# ------------------------------------------------------------------- groups
def _add_input_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("inputs")
    group.add_argument("inputs", nargs="*", help="sprite sheets and/or folders of frames")
    group.add_argument("--anim", action="append", metavar="NAME=PATH", help="explicitly name an animation (repeatable)")
    group.add_argument("-c", "--config", type=Path, help="anchorpivot.toml / .json project file")
    group.add_argument("--frame-size", type=_size, metavar="WxH", help="cell size of input sheets")
    group.add_argument("--grid", type=_grid, metavar="COLSxROWS", help="grid shape of input sheets")
    group.add_argument("--frames", type=int, metavar="N", help="number of frames in each input sheet")
    group.add_argument("--sheet-margin", type=int, default=0, help="border around the cells of input sheets")
    group.add_argument("--sheet-spacing", type=int, default=0, help="gap between the cells of input sheets")
    group.add_argument("--pattern", default=None, metavar="REGEX", help="regex with (?P<anim>) and (?P<index>) groups for loose frame files")
    group.add_argument("--fps", type=float, default=10.0, help="frames per second written into Godot resources (default: 10)")
    group.add_argument("--no-loop", action="store_true", help="mark animations as non-looping")
    group.add_argument("--name", help="project name (defaults to the common prefix of the inputs)")


def _add_measure_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("silhouette")
    group.add_argument("--alpha-threshold", type=int, default=8, metavar="0-255", help="alpha at/above which a pixel is content (default: 8)")
    group.add_argument("--solid-threshold", type=int, default=128, metavar="0-255",
                       help="alpha at/above which a pixel is body; soft contact shadows below it never drag the ground line down (default: 128)")
    group.add_argument("--foot-band", type=int, default=3, metavar="PX", help="rows above the lowest body pixel treated as the feet (default: 3)")
    group.add_argument("--largest-blob", action="store_true", help="ignore every blob but the biggest (particles, weapon trails)")
    group.add_argument("--min-blob-area", type=int, default=0, metavar="PX", help="ignore blobs smaller than this many pixels")


def _add_solve_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("alignment")
    group.add_argument("--anchor", default="feet", choices=ANCHOR_CHOICES, help="what the pivot is measured from (default: feet)")
    group.add_argument("--mode", default="auto", choices=("auto", "rigid", "per-frame"),
                       help="auto = flatten wobble, keep real motion; rigid = shift each sheet as a whole; per-frame = pin every frame (default: auto)")
    group.add_argument("--axes", default="xy", choices=("xy", "x", "y", "none"), help="axes the tool may correct (default: xy)")
    group.add_argument("--ground", dest="ground_estimator", default="contact",
                       metavar="EST", help="ground line estimator: contact|median|mean|min|max|pNN (default: contact)")
    group.add_argument("--center-estimator", default="median", metavar="EST", help="estimator for non-ground anchors (default: median)")
    group.add_argument("--contact-tolerance", type=float, default=1.5, metavar="PX", help="how close to the floor counts as 'touching' (default: 1.5)")
    group.add_argument("--jitter", dest="jitter_tolerance", type=float, default=2.0, metavar="PX",
                       help="in auto mode, wobble up to this size is treated as render error and flattened (default: 2.0)")
    group.add_argument("--outlier-k", type=float, default=3.0, metavar="K", help="robust-sigma multiplier for outlier frames (default: 3.0)")
    group.add_argument("--reference", dest="reference_anim", metavar="ANIM", help="align everything to this animation (e.g. idle)")
    group.add_argument("--canonical", type=_point, metavar="X,Y", help="force the canonical anchor, relative to the frame centre")
    group.add_argument("--fixed-anchor", type=_point, metavar="X,Y", help="anchor point for --anchor fixed")
    group.add_argument("--remove-root-motion", action="store_true", help="pin horizontal travel that was baked into the render")
    group.add_argument("--flatten-outliers", action="store_true",
                       help="also pin frames whose anchor is a statistical outlier (default: they keep the animation-wide shift)")


def _add_layout_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("output canvas")
    group.add_argument("--canvas", default="auto", metavar="auto|source|WxH", help="output canvas (default: auto = fit all aligned content)")
    group.add_argument("--pivot-at", default="content", choices=("content", "center"),
                       help="content = tight canvas + reported offset (default); center = pivot forced to the canvas centre so Godot defaults need no offset")
    group.add_argument("--padding", type=int, default=0, metavar="PX", help="extra transparent border around the content")
    group.add_argument("--even-canvas", action="store_true", help="round the canvas up to even dimensions")
    group.add_argument("--no-subpixel-fit", action="store_true", help="do not nudge the pivot inside the pixel grid to reduce rounding error")


def _add_threshold_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("tolerances")
    group.add_argument("--max-sheet-offset", type=float, default=0.5, metavar="PX", help="allowed ground difference between sheets (default: 0.5)")
    group.add_argument("--max-hop", type=float, default=0.75, metavar="PX", help="allowed vertical wobble inside an animation (default: 0.75)")
    group.add_argument("--max-drift", type=float, default=0.75, metavar="PX", help="allowed horizontal wobble inside an animation (default: 0.75)")
    group.add_argument("--max-root-motion", type=float, default=1.5, metavar="PX", help="travel above this is reported as root motion (default: 1.5)")
    group.add_argument("--strict", action="store_true", help="treat warnings as errors")


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("output")
    group.add_argument("--no-color", action="store_true", help="disable ANSI colour")
    group.add_argument("-q", "--quiet", action="store_true", help="only print warnings and errors")
    group.add_argument("--json", dest="json_out", action="store_true", help="print the manifest as JSON on stdout")
    group.add_argument("--level", default="info", choices=("info", "warn", "error"), help="minimum finding level to print (default: info)")


# ------------------------------------------------------------------ builder
class _HelpFormatter(argparse.ArgumentDefaultsHelpFormatter):
    """Show defaults, but never twice and never a pointless ``None``."""

    def _get_help_string(self, action: argparse.Action) -> str:
        text = action.help or ""
        if "(default" in text or "%(default)" in text:
            return text
        if action.default is None or action.default is False or action.default is argparse.SUPPRESS:
            return text
        return super()._get_help_string(action)


def build_parser() -> argparse.ArgumentParser:
    anchors = "\n".join(f"    {name:<14} {help_}" for name, help_ in ANCHOR_HELP.items())
    parser = argparse.ArgumentParser(
        prog="anchor-pivot",
        description=(
            "Inspect rendered 2D sprite frames and normalise feet/ground/centre pivots across every "
            "animation frame so characters stop hopping, sinking or drifting between sheets in Godot."
        ),
        epilog="anchor strategies:\n" + anchors,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-V", "--version", action="version", version=f"anchor-pivot {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    insp = sub.add_parser("inspect", help="measure sheets and report misalignment (read-only)",
                          formatter_class=_HelpFormatter)
    for add in (_add_input_args, _add_measure_args, _add_solve_args, _add_layout_args, _add_threshold_args, _add_common_args):
        add(insp)
    insp.add_argument("--frames-table", action="store_true", help="also print every frame's measurements")
    insp.set_defaults(func=cmd_inspect)

    align = sub.add_parser("align", help="compute pivots and write a manifest / Godot offsets (no pixels touched)",
                           formatter_class=_HelpFormatter)
    for add in (_add_input_args, _add_measure_args, _add_solve_args, _add_layout_args, _add_threshold_args, _add_common_args):
        add(align)
    _add_export_args(align, DEFAULT_EMIT_ALIGN, "margin")
    align.set_defaults(func=cmd_align)

    bake_cmd = sub.add_parser("bake", help="write re-centred frames/sheets with one shared pivot",
                              formatter_class=_HelpFormatter)
    for add in (_add_input_args, _add_measure_args, _add_solve_args, _add_layout_args, _add_threshold_args, _add_common_args):
        add(bake_cmd)
    _add_export_args(bake_cmd, DEFAULT_EMIT_BAKE, "baked")
    group = bake_cmd.add_argument_group("baking")
    group.add_argument("--sheet", default="strip", choices=SHEET_LAYOUTS, help="how baked frames are packed (default: strip)")
    group.add_argument("--columns", type=int, help="columns for --sheet grid")
    group.add_argument("--out-spacing", type=int, default=0, metavar="PX", help="gap between cells of the baked sheet")
    group.add_argument("--out-margin", type=int, default=0, metavar="PX", help="border around the baked sheet")
    group.add_argument("--write-frames", action="store_true", help="also write every frame as its own PNG")
    group.add_argument("--dry-run", action="store_true", help="compute everything and list the files, but write nothing")
    bake_cmd.set_defaults(func=cmd_bake)

    doctor = sub.add_parser("doctor", help="CI gate: exit non-zero when sheets are misaligned",
                            formatter_class=_HelpFormatter)
    for add in (_add_input_args, _add_measure_args, _add_solve_args, _add_threshold_args, _add_common_args):
        add(doctor)
    doctor.add_argument("--fail-on", default="warn", choices=("warn", "error", "never"), help="severity that fails the run (default: warn)")
    doctor.set_defaults(func=cmd_doctor)

    report = sub.add_parser("report", help="write the interactive HTML inspector",
                            formatter_class=_HelpFormatter)
    for add in (_add_input_args, _add_measure_args, _add_solve_args, _add_layout_args, _add_threshold_args, _add_common_args):
        add(report)
    report.add_argument("-o", "--out", type=Path, default=Path("anchor-pivot-report.html"), help="output .html path")
    report.add_argument("--max-embed-mb", type=float, default=24.0, help="stop embedding images past this budget")
    report.set_defaults(func=cmd_report)

    init = sub.add_parser("init", help="write a starter anchorpivot.toml (and optionally the Godot addon)")
    init.add_argument("directory", nargs="?", type=Path, default=Path("."), help="where to write the config")
    init.add_argument("--name", default="character", help="project name")
    init.add_argument("--godot-addon", type=Path, metavar="DIR", help="also write the Godot runtime helper into DIR")
    init.add_argument("--force", action="store_true", help="overwrite an existing config")
    init.add_argument("--no-color", action="store_true")
    init.set_defaults(func=cmd_init)

    return parser


def _add_export_args(parser: argparse.ArgumentParser, default_emit: str, default_tres_mode: str) -> None:
    group = parser.add_argument_group("exports")
    group.add_argument("-o", "--out", type=Path, default=Path("anchor-pivot-out"), help="output directory")
    group.add_argument("--emit", type=_emit_set, default=_emit_set(default_emit),
                       help=f"comma separated: {', '.join(EMIT_CHOICES)} (default: {default_emit})")
    group.add_argument("--tres-mode", default=default_tres_mode, choices=("baked", "margin"),
                       help="baked = point at the baked sheets; margin = keep original art and re-pad with AtlasTexture margins")
    group.add_argument("--res-root", default="res://", metavar="PATH", help="res:// prefix used inside the generated .tres")
    group.add_argument("--compact-json", action="store_true", help="write the manifest without indentation")


# -------------------------------------------------------------- shared work
def _load_project(args: argparse.Namespace) -> Tuple[Project, ImageCache, dict]:
    cache = ImageCache()
    settings: dict = {}
    if getattr(args, "config", None):
        project, settings = load_project_config(args.config, cache)
        if args.inputs:
            raise SourceError("pass either --config or positional inputs, not both")
    else:
        if not args.inputs and not args.anim:
            raise SourceError("nothing to do: pass a sheet, a folder of frames, --anim NAME=PATH or --config")
        project = discover(
            args.inputs,
            named=args.anim,
            frame_size=args.frame_size,
            grid=args.grid,
            frames=args.frames,
            margin=args.sheet_margin,
            spacing=args.sheet_spacing,
            pattern=args.pattern or r"^(?P<anim>.*?)[ _\-\.]*(?P<index>\d+)$",
            fps=args.fps,
            loop=not args.no_loop,
            project_name=args.name,
            cache=cache,
        )
    return project, cache, settings


def _options_from(args: argparse.Namespace, settings: dict) -> Tuple[MeasureOptions, SolveOptions, LayoutOptions, Thresholds]:
    def pick(key: str, value):
        """Config file provides defaults; explicit CLI flags win."""
        return settings.get(key, value) if key in settings else value

    measure = MeasureOptions(
        alpha_threshold=int(pick("alpha_threshold", args.alpha_threshold)),
        solid_threshold=int(pick("solid_threshold", args.solid_threshold)),
        foot_band=int(pick("foot_band", args.foot_band)),
        min_component_area=int(pick("min_blob_area", args.min_blob_area)),
        largest_component_only=bool(pick("largest_blob", args.largest_blob)),
    )
    solve = SolveOptions(
        anchor=str(pick("anchor", args.anchor)),
        mode=str(pick("mode", args.mode)),
        axes=str(pick("axes", args.axes)),
        ground_estimator=str(pick("ground", args.ground_estimator)),
        center_estimator=str(pick("center_estimator", args.center_estimator)),
        contact_tolerance=float(pick("contact_tolerance", args.contact_tolerance)),
        outlier_k=float(pick("outlier_k", args.outlier_k)),
        jitter_tolerance=float(pick("jitter_tolerance", args.jitter_tolerance)),
        reference_anim=pick("reference_anim", args.reference_anim) or settings.get("reference_anim"),
        canonical=tuple(args.canonical) if args.canonical else None,
        fixed_anchor=tuple(args.fixed_anchor) if args.fixed_anchor else None,
        remove_root_motion=bool(pick("remove_root_motion", args.remove_root_motion)),
        hold_outliers=(False if args.flatten_outliers else settings.get("hold_outliers")),
    )
    layout = LayoutOptions(
        canvas=str(pick("canvas", getattr(args, "canvas", "auto"))),
        pivot_at=str(pick("pivot_at", getattr(args, "pivot_at", "content"))),
        padding=int(pick("padding", getattr(args, "padding", 0))),
        even_canvas=bool(pick("even_canvas", getattr(args, "even_canvas", False))),
        optimize_subpixel=not getattr(args, "no_subpixel_fit", False),
    )
    thresholds = Thresholds(
        max_sheet_offset=float(pick("max_sheet_offset", args.max_sheet_offset)),
        max_hop=float(pick("max_hop", args.max_hop)),
        max_drift=float(pick("max_drift", args.max_drift)),
        max_root_motion=float(pick("max_root_motion", getattr(args, "max_root_motion", 1.5))),
        strict=bool(getattr(args, "strict", False)),
    )
    return measure, solve, layout, thresholds


def _run_analysis(args: argparse.Namespace):
    project, cache, settings = _load_project(args)
    measure, solve_opts, layout_opts, thresholds = _options_from(args, settings)
    result = analyze(
        project,
        measure_options=measure,
        solve_options=solve_opts,
        layout_options=layout_opts,
        thresholds=thresholds,
        cache=cache,
    )
    return result, thresholds


def _style(args: argparse.Namespace) -> textreport.Style:
    return textreport.Style(False if getattr(args, "no_color", False) else None)


def _print_core(result, style, args, title: str) -> None:
    out = []
    out.append(textreport.header(result, style, title))
    out.append("")
    out.append(textreport.animation_table(result.solution, result.layout, style))
    out.append("")
    out.append(textreport.summary(result, style))
    out.append("")
    out.append(textreport.issues_block(result.issues, style, min_level=getattr(args, "level", "info")))
    print("\n".join(p for p in out if p is not None))


# ----------------------------------------------------------------- commands
def cmd_inspect(args: argparse.Namespace) -> int:
    result, thresholds = _run_analysis(args)
    style = _style(args)
    if args.json_out:
        manifest = build_manifest(result.project, result.solution, result.layout, issues=result.issues)
        print(json.dumps(manifest, indent=2))
        return exit_code(result.issues, fail_on="error")
    if not args.quiet:
        _print_core(result, style, args, f"anchor-pivot {__version__} · inspect")
        if args.frames_table:
            for anim in result.solution.animations:
                print(f"\n  {anim.name}")
                print(textreport.frame_table(anim, style, result.layout))
        print()
        print(textreport.Style(False)("  next: `anchor-pivot bake` to write aligned sheets, or `anchor-pivot align` to keep the pixels and emit offsets."))
    return exit_code(result.issues, fail_on="error")


def cmd_align(args: argparse.Namespace) -> int:
    result, thresholds = _run_analysis(args)
    style = _style(args)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    written: List[Path] = []
    emit = args.emit

    manifest = build_manifest(result.project, result.solution, result.layout, issues=result.issues, out_dir=out_dir)
    if "json" in emit:
        written.append(write_manifest(out_dir / f"{result.project.name}_pivots.json", manifest, compact=args.compact_json))
    if "gd" in emit:
        written.append(write_gdscript(out_dir / f"{result.project.name}_pivots.gd", result.solution, result.layout))
    if "tres" in emit:
        problems = sanity_check_margins(result.layout, result.solution) if args.tres_mode == "margin" else []
        written.append(
            write_sprite_frames(
                out_dir / f"{result.project.name}_frames.tres",
                result.project,
                result.solution,
                result.layout,
                mode=args.tres_mode,
                res_root=args.res_root,
                out_dir=out_dir,
                cache=result.cache,
            )
        )
        for problem in problems:
            print(style(f"  warn  {problem}", textreport.YELLOW))
    if "html" in emit:
        written.append(
            write_html_report(
                out_dir / f"{result.project.name}_report.html",
                result.project,
                result.solution,
                result.layout,
                result.issues,
                cache=result.cache,
            )
        )
    if "addon" in emit:
        written.extend(write_godot_addon(out_dir / "addons" / "anchor_pivot"))

    if args.json_out:
        print(json.dumps(manifest, indent=2))
        return exit_code(result.issues, fail_on="error")
    if not args.quiet:
        _print_core(result, style, args, f"anchor-pivot {__version__} · align")
        print()
        print(textreport.written_files(written, style))
        print(f"\n  pixels untouched — apply {style('sprite_offset', textreport.BOLD)} per frame (see the generated .gd / manifest).")
    return exit_code(result.issues, fail_on="error")


def cmd_bake(args: argparse.Namespace) -> int:
    result, thresholds = _run_analysis(args)
    style = _style(args)
    out_dir = Path(args.out)
    dry = bool(args.dry_run)
    if not dry:
        out_dir.mkdir(parents=True, exist_ok=True)
    emit = args.emit

    bake_options = BakeOptions(
        sheet="none" if "sheets" not in emit else args.sheet,
        columns=args.columns,
        spacing=args.out_spacing,
        margin=args.out_margin,
        write_frames=("frames" in emit) or args.write_frames,
        dry_run=args.dry_run,
    )
    bake_result = bake(result.project, result.solution, result.layout, out_dir, options=bake_options, cache=result.cache)

    written: List[Path] = list(bake_result.files)
    manifest = build_manifest(result.project, result.solution, result.layout, bake_result, result.issues, out_dir=out_dir)
    if "json" in emit:
        path = out_dir / f"{result.project.name}_pivots.json"
        written.append(path if dry else write_manifest(path, manifest, compact=args.compact_json))
    if "gd" in emit:
        path = out_dir / f"{result.project.name}_pivots.gd"
        written.append(path if dry else write_gdscript(path, result.solution, result.layout, baked=True))
    if "tres" in emit:
        mode = args.tres_mode if bake_result.animations else "margin"
        path = out_dir / f"{result.project.name}_frames.tres"
        written.append(
            path
            if dry
            else write_sprite_frames(
                path,
                result.project,
                result.solution,
                result.layout,
                mode=mode,
                bake_result=bake_result,
                res_root=args.res_root,
                out_dir=out_dir,
                cache=result.cache,
            )
        )
    if "html" in emit:
        path = out_dir / f"{result.project.name}_report.html"
        written.append(
            path
            if dry
            else write_html_report(
                path,
                result.project,
                result.solution,
                result.layout,
                result.issues,
                cache=result.cache,
            )
        )
    if "addon" in emit:
        addon_dir = out_dir / "addons" / "anchor_pivot"
        if dry:
            written.extend(addon_dir / n for n in ("plugin.cfg", "plugin.gd", "anchor_pivot_sprite_2d.gd", "README.md"))
        else:
            written.extend(write_godot_addon(addon_dir))

    if args.json_out:
        print(json.dumps(manifest, indent=2))
        return exit_code(result.issues, fail_on="error")
    if not args.quiet:
        _print_core(result, style, args, f"anchor-pivot {__version__} · bake")
        print()
        print(textreport.written_files(written, style, out_dir.parent, verb="would write" if dry else "wrote"))
        if bake_result.clipped:
            print(style(f"  {bake_result.clipped} frame(s) lost pixels to the canvas — raise --padding or use --canvas auto", textreport.RED))
        if dry:
            print(style("  dry run: nothing was written", textreport.YELLOW))
        else:
            print(f"\n  drop {style(f'{out_dir}/sheets/*.png', textreport.BOLD)} into Godot: every animation now shares one canvas and one pivot.")
    return exit_code(result.issues, fail_on="error")


def cmd_doctor(args: argparse.Namespace) -> int:
    args.canvas = "auto"
    args.pivot_at = "content"
    args.padding = 0
    result, thresholds = _run_analysis(args)
    style = _style(args)
    if args.json_out:
        manifest = build_manifest(result.project, result.solution, result.layout, issues=result.issues)
        print(json.dumps(manifest, indent=2))
    elif not args.quiet:
        _print_core(result, style, args, f"anchor-pivot {__version__} · doctor")
    counts = count_by_level(result.issues)
    fail_on = args.fail_on
    code = 0 if fail_on == "never" else exit_code(result.issues, fail_on=fail_on)
    if not args.quiet and not args.json_out:
        verdict = (
            style("PASS", textreport.GREEN)
            if code == 0
            else style("FAIL", textreport.RED) + f" ({counts['error']} error / {counts['warn']} warn, failing on {fail_on})"
        )
        print(f"\n  verdict: {verdict}")
    return code


def cmd_report(args: argparse.Namespace) -> int:
    result, thresholds = _run_analysis(args)
    style = _style(args)
    target = Path(args.out)
    if target.is_dir() or target.suffix.lower() not in (".html", ".htm"):
        target = target / f"{result.project.name}_report.html"
    path = write_html_report(
        target,
        result.project,
        result.solution,
        result.layout,
        result.issues,
        cache=result.cache,
        max_embed_mb=args.max_embed_mb,
    )
    if not args.quiet:
        _print_core(result, style, args, f"anchor-pivot {__version__} · report")
        print()
        print(textreport.written_files([path], style))
    return exit_code(result.issues, fail_on="error")


def cmd_init(args: argparse.Namespace) -> int:
    style = _style(args)
    directory = Path(args.directory)
    directory.mkdir(parents=True, exist_ok=True)
    config = directory / "anchorpivot.toml"
    if config.exists() and not args.force:
        print(style(f"  {config} already exists (use --force to overwrite)", textreport.YELLOW))
    else:
        config.write_text(CONFIG_TEMPLATE.format(name=args.name), encoding="utf-8")
        print(f"  {style('wrote', textreport.GREEN)} {config}")
    if args.godot_addon:
        for path in write_godot_addon(args.godot_addon):
            print(f"  {style('wrote', textreport.GREEN)} {path}")
    return 0


# --------------------------------------------------------------------- main
def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except SourceError as exc:
        print(f"anchor-pivot: {exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print(f"anchor-pivot: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:  # pragma: no cover
        return 130


def run() -> None:
    """Console-script entry point (``anchor-pivot``)."""
    raise SystemExit(main())


if __name__ == "__main__":  # pragma: no cover
    run()
