"""Command line: init · demo · check · bake · pack-frames · pack · watch · serve · rollback"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import bake as bake_mod
from . import demo as demo_mod
from . import diffengine, promote as promote_mod, report as report_mod
from .config import Config, DEFAULT_TOML, SheetSpec


# ------------------------------------------------------------------ helpers
def _cfg_or_default(args) -> Config:
    cfg_path = getattr(args, "config", None)
    if cfg_path and Path(cfg_path).exists():
        return Config.load(cfg_path)
    cfg = Config(root=Path.cwd())
    if getattr(args, "frame_width", None):
        cfg.sheet = SheetSpec(frame_width=args.frame_width,
                              frame_height=args.frame_height or args.frame_width,
                              columns=args.columns or 0)
    return cfg


def _print_summary(rep) -> None:
    icon = {"PASS": "✅", "WARN": "⚠️ ", "FAIL": "❌"}[rep.verdict]
    s = rep.summary
    print(f"{icon} {rep.asset or 'sheet'}: {rep.verdict} — "
          f"{s.get('regressions', 0)} regression(s), {s.get('changed', 0)} changed, "
          f"{s.get('minor', 0)} minor, {s.get('unchanged', 0)} unchanged "
          f"(max bbox shift {s.get('max_bbox_shift', 0):.1f}px, "
          f"max palette drift {s.get('max_palette_drift', 0):.1f})")
    for f in rep.frames:
        if f.status in ("regression", "changed"):
            print(f"   frame {f.index} [{f.animation or '-'}] {f.status.upper()}: "
                  + "; ".join(f.reasons))


def _write_reports(cfg, rep, args) -> dict:
    state = cfg.abspath(cfg.state_dir)
    out_json = getattr(args, "json", None) or str(state / "report.json")
    out_html = getattr(args, "html", None) or str(state / "report.html")
    report_mod.report_json(rep, out_json)
    report_mod.report_html(rep, cfg, out_html, title=rep.asset)
    print(f"   report: {out_html}\n           {out_json}")
    return {"json": out_json, "html": out_html}


def run_check(cfg: Config, asset_name: str, candidate: str, baseline: str,
              args=None, do_promote: bool = False, force: bool = False) -> tuple:
    rep = diffengine.compare_sheets(baseline, candidate, cfg, asset_name)
    _print_summary(rep)
    if args is not None:
        _write_reports(cfg, rep, args)
    info = None
    if do_promote:
        asset = next((a for a in cfg.assets if a.name == asset_name), None)
        if asset is None:
            raise SystemExit("pack needs the asset defined in packer.toml [[assets]]")
        try:
            info = promote_mod.promote(cfg, asset, rep, force=force)
            print(f"📦 promoted -> {info['promoted']} "
                  f"(backup: {info['backup'] or 'none — first build'})")
            print(f"   Godot: {info['spriteframes']}\n          {info['manifest']}")
        except promote_mod.GateError as exc:
            print(f"🚧 GATE BLOCKED: {exc}")
    return rep, info


# ------------------------------------------------------------------ commands
def cmd_init(args) -> int:
    root = Path(args.dir)
    (root / ".packer" / "staging").mkdir(parents=True, exist_ok=True)
    (root / "art").mkdir(exist_ok=True)
    (root / "game" / "sprites").mkdir(parents=True, exist_ok=True)
    cfg_file = root / "packer.toml"
    if not cfg_file.exists():
        cfg_file.write_text(DEFAULT_TOML, encoding="utf-8")
    godot = root / "game" / "project.godot"
    if not godot.exists():
        godot.write_text('; Engine configuration file.\nconfig_version=5\n\n'
                         '[application]\nconfig/name="My Game"\n', encoding="utf-8")
    print(f"initialized {root}/  (packer.toml, .packer/staging, art/, game/sprites/)")
    print("next: drop a .blend in art/, bake with `packer bake`, gate with `packer pack`")
    return 0


def cmd_demo(args) -> int:
    out = Path(args.out)
    files = demo_mod.make_demo(out)
    cfg = Config(root=Path.cwd())
    cfg.sheet = SheetSpec(frame_width=demo_mod.FW, frame_height=demo_mod.FH,
                          columns=demo_mod.COLS)
    cfg.state_dir = str(out)
    from .config import Animation
    cfg.animations = [Animation("idle", row=0, frames=4), Animation("run", row=1, frames=4)]
    print(f"demo sheets: {files['baseline']}  vs  {files['candidate']}")
    rep, _ = run_check(cfg, "knight (demo)", str(files["candidate"]),
                       str(files["baseline"]), args)
    print("\nexpected: frame 2 bbox shift, frame 5 palette drift, frame 6 cropped → FAIL")
    return 2 if rep.verdict == "FAIL" else 0


def cmd_check(args) -> int:
    cfg = _cfg_or_default(args)
    candidate, baseline = args.candidate, args.baseline
    asset_name = args.asset or ""
    if not candidate and cfg.assets:
        a = cfg.assets[0]
        asset_name = a.name
        candidate = str(cfg.abspath(a.candidate))
        baseline = str(cfg.abspath(a.resolved_baseline()))
    if not candidate:
        raise SystemExit("provide --candidate (and --baseline) or define [[assets]]")
    rep, _ = run_check(cfg, asset_name, candidate, baseline or "", args)
    return 2 if rep.verdict == "FAIL" else 0


def cmd_pack(args) -> int:
    cfg = Config.load(args.config)
    assets = [a for a in cfg.assets if not args.asset or a.name == args.asset]
    if not assets:
        raise SystemExit("no matching [[assets]] in packer.toml")
    worst = 0
    for a in assets:
        rep, _ = run_check(cfg, a.name, str(cfg.abspath(a.candidate)),
                           str(cfg.abspath(a.resolved_baseline())), args,
                           do_promote=True, force=args.force)
        worst = max(worst, 2 if rep.verdict == "FAIL" else 0)
    return worst


def cmd_bake(args) -> int:
    cfg = _cfg_or_default(args)
    out = args.out or str(cfg.abspath(cfg.staging_dir) / (Path(args.blend).stem + ".png"))
    result = bake_mod.bake_blend(args.blend, out, cfg)
    print(f"🎬 baked {args.blend} -> {result}")
    return 0


def cmd_pack_frames(args) -> int:
    cfg = _cfg_or_default(args)
    result = bake_mod.pack_frames_dir(args.frames, args.out, cfg)
    print(f"🧩 packed frames from {args.frames} -> {result}")
    return 0


def cmd_watch(args) -> int:
    cfg = Config.load(args.config)
    from . import watcher

    def on_change(changed: list[str]):
        for a in cfg.assets:
            blend_changed = a.blend and str(cfg.abspath(a.blend)) in changed
            if blend_changed and not args.no_bake:
                try:
                    bake_mod.bake_blend(cfg.abspath(a.blend),
                                        cfg.abspath(a.candidate), cfg)
                    print(f"[watch] baked {a.blend} -> {a.candidate}")
                except Exception as exc:
                    print(f"[watch] bake skipped/failed for {a.name}: {exc}")
            run_check(cfg, a.name, str(cfg.abspath(a.candidate)),
                      str(cfg.abspath(a.resolved_baseline())), args,
                      do_promote=cfg.auto_promote or args.promote)

    watcher.watch(cfg, on_change, poll=args.poll, debounce=args.debounce,
                  iterations=args.iterations)
    return 0


def cmd_serve(args) -> int:
    from . import server
    cfg = _cfg_or_default(args)
    if getattr(args, "state_dir", None):
        cfg.state_dir = args.state_dir
    state = cfg.abspath(cfg.state_dir)
    cache: dict = {}

    def provider(run: bool = False):
        if run or "rep" not in cache:
            try:
                if cfg.assets:
                    a = cfg.assets[0]
                    rep = diffengine.compare_sheets(cfg.abspath(a.resolved_baseline()),
                                                    cfg.abspath(a.candidate), cfg, a.name)
                elif (state / "report.json").exists():
                    return json.loads((state / "report.json").read_text(encoding="utf-8"))
                else:
                    return None
                cache["rep"] = rep.to_dict()
                report_mod.report_html(rep, cfg, state / "report.html", title=rep.asset)
                report_mod.report_json(rep, state / "report.json")
            except Exception as exc:
                return {"error": str(exc)}
        return cache["rep"]

    server.serve(state, provider, port=args.port)
    return 0


def cmd_rollback(args) -> int:
    cfg = Config.load(args.config)
    asset = next((a for a in cfg.assets if a.name == args.asset), None)
    if asset is None:
        raise SystemExit(f"asset {args.asset!r} not in packer.toml")
    restored = promote_mod.rollback(cfg, asset)
    print(f"⏪ rolled {asset.name} back to {restored}")
    return 0


# ---------------------------------------------------------------------- main
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="packer",
        description="3D-to-2D Diff & Regressions Packer — diff newly baked sprite "
                    "sheets against the previous build before they overwrite "
                    "the assets your Godot scenes point to.")
    p.add_argument("--config", default="packer.toml")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="scaffold packer.toml + folders")
    s.add_argument("--dir", default="."); s.set_defaults(fn=cmd_init)

    s = sub.add_parser("demo", help="generate demo sheets with known regressions and diff them")
    s.add_argument("--out", default="demo_out"); s.set_defaults(fn=cmd_demo)

    s = sub.add_parser("check", help="diff a candidate sheet against the baseline")
    s.add_argument("--candidate"); s.add_argument("--baseline"); s.add_argument("--asset")
    s.add_argument("--frame-width", type=int); s.add_argument("--frame-height", type=int)
    s.add_argument("--columns", type=int); s.add_argument("--json"); s.add_argument("--html")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("bake", help="render a .blend with Blender and pack the sheet")
    s.add_argument("blend"); s.add_argument("--out")
    s.add_argument("--frame-width", type=int); s.add_argument("--frame-height", type=int)
    s.add_argument("--columns", type=int); s.set_defaults(fn=cmd_bake)

    s = sub.add_parser("pack-frames", help="tile a folder of PNG frames into a sheet")
    s.add_argument("frames"); s.add_argument("--out", required=True)
    s.add_argument("--frame-width", type=int, default=128)
    s.add_argument("--frame-height", type=int); s.add_argument("--columns", type=int)
    s.set_defaults(fn=cmd_pack_frames)

    s = sub.add_parser("pack", help="check + promote passing sheets over the Godot assets")
    s.add_argument("--asset"); s.add_argument("--force", action="store_true",
                   help="promote even on FAIL (previous build is still backed up)")
    s.add_argument("--json"); s.add_argument("--html"); s.set_defaults(fn=cmd_pack)

    s = sub.add_parser("watch", help="watch .blend/candidate files and re-run the pipeline")
    s.add_argument("--poll", type=float, default=1.0); s.add_argument("--debounce", type=float, default=2.0)
    s.add_argument("--iterations", type=int, help=argparse.SUPPRESS)
    s.add_argument("--no-bake", action="store_true", help="only re-diff, never call Blender")
    s.add_argument("--promote", action="store_true", help="promote when the gate passes")
    s.add_argument("--json"); s.add_argument("--html"); s.set_defaults(fn=cmd_watch)

    s = sub.add_parser("serve", help="serve the latest report as a dashboard")
    s.add_argument("--port", type=int, default=8321)
    s.add_argument("--state-dir", help="folder holding report.json/report.html (default: config state_dir)")
    s.add_argument("--frame-width", type=int); s.add_argument("--frame-height", type=int)
    s.add_argument("--columns", type=int); s.set_defaults(fn=cmd_serve)

    s = sub.add_parser("rollback", help="restore the newest backup of an asset")
    s.add_argument("asset"); s.set_defaults(fn=cmd_rollback)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
