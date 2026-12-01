import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from packer import analyze, bake, diffengine, demo, godot, promote
from packer.config import Animation, Asset, Config, SheetSpec


@pytest.fixture()
def cfg(tmp_path):
    c = Config(root=tmp_path)
    c.sheet = SheetSpec(frame_width=64, frame_height=64, columns=4)
    c.animations = [Animation("idle", row=0, frames=4), Animation("run", row=1, frames=4)]
    c.state_dir = ".packer"
    return c


def test_identical_sheets_pass(tmp_path, cfg):
    demo.make_sheet(tmp_path / "a.png", "old")
    rep = diffengine.compare_sheets(tmp_path / "a.png", tmp_path / "a.png", cfg, "k")
    assert rep.verdict == "PASS" and rep.identical_file
    assert all(f.status == "unchanged" for f in rep.frames)


def test_demo_regressions_are_caught(tmp_path, cfg):
    files = demo.make_demo(tmp_path)
    rep = diffengine.compare_sheets(files["baseline"], files["candidate"], cfg, "knight")
    assert rep.verdict == "FAIL"
    by_index = {f.index: f for f in rep.frames}
    assert by_index[2].status == "regression" and by_index[2].bbox_shift >= 8
    assert by_index[5].status == "regression" and by_index[5].palette["weighted_drift"] > 20
    assert by_index[6].status == "regression" and by_index[6].clips_edge_new
    assert by_index[0].status in ("unchanged", "minor")
    assert rep.summary["regressions"] >= 3


def test_empty_frame_flip_is_regression(tmp_path, cfg):
    old = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    old.save(tmp_path / "old.png")
    demo.make_sheet(tmp_path / "new.png", "old")
    rep = diffengine.compare_sheets(tmp_path / "old.png", tmp_path / "new.png", cfg, "k")
    assert rep.verdict == "FAIL"
    assert any("gained content" in r for f in rep.frames for r in f.reasons)


def test_slice_and_bbox():
    arr = np.zeros((64, 128, 4), dtype=np.uint8)
    arr[10:20, 70:90, 3] = 255
    frames = analyze.slice_frames(arr, SheetSpec(64, 64, columns=2))
    assert len(frames) == 2
    assert analyze.content_bbox(frames[0]).empty
    bb = analyze.content_bbox(frames[1])
    assert (bb.x0, bb.y0, bb.x1, bb.y1) == (6, 10, 25, 19)
    assert not bb.touches_edge(64, 64)


def test_palette_drift_same_and_different():
    f = np.zeros((16, 16, 4), dtype=np.uint8)
    f[..., 3] = 255
    f[..., :3] = (200, 30, 30)
    same = analyze.palette_drift(analyze.dominant_colors(f), analyze.dominant_colors(f))
    g = f.copy(); g[..., :3] = (30, 30, 220)
    diff = analyze.palette_drift(analyze.dominant_colors(f), analyze.dominant_colors(g))
    assert same["drift"] == 0.0 and diff["drift"] > 100


def test_gate_blocks_fail_and_promotes_pass(tmp_path, cfg):
    files = demo.make_demo(tmp_path / "art")
    target = tmp_path / "game" / "sprites" / "knight.png"
    target.parent.mkdir(parents=True)
    Image.open(files["baseline"]).save(target)
    asset = Asset(name="knight", candidate=str(files["candidate"]),
                  target=str(target), godot_res="res://sprites/knight.png")
    cfg.assets = [asset]

    bad = diffengine.compare_sheets(files["baseline"], files["candidate"], cfg, "knight")
    with pytest.raises(promote.GateError):
        promote.promote(cfg, asset, bad)
    assert analyze.sha256_file(target) == analyze.sha256_file(files["baseline"])

    good = diffengine.compare_sheets(files["baseline"], files["baseline"], cfg, "knight")
    info = promote.promote(cfg, asset, good)
    assert Path(info["backup"]).exists()          # previous build preserved
    manifest = json.loads(Path(info["manifest"]).read_text())
    assert manifest["frame_count"] == 8 and manifest["animations"][0]["name"] == "idle"
    tres = Path(info["spriteframes"]).read_text()
    assert 'type="SpriteFrames"' in tres and "Rect2(" in tres

    restored = promote.rollback(cfg, asset)
    assert restored.exists()


def test_pack_frames_tiles_in_order(tmp_path, cfg):
    d = tmp_path / "frames"; d.mkdir()
    for i, color in enumerate([(255, 0, 0), (0, 255, 0), (0, 0, 255)]):
        Image.new("RGBA", (64, 64), color + (255,)).save(d / f"f{i}.png")
    out = bake.pack_frames_dir(d, tmp_path / "sheet.png", cfg)
    arr = analyze.load_rgba(out)
    assert arr.shape == (64, 256, 4)
    assert tuple(arr[0, 0, :3]) == (255, 0, 0) and tuple(arr[0, 128, :3]) == (0, 0, 255)


def test_first_build_without_baseline(tmp_path, cfg):
    demo.make_sheet(tmp_path / "new.png", "old")
    rep = diffengine.compare_sheets(tmp_path / "missing.png", tmp_path / "new.png", cfg, "k")
    assert rep.verdict == "WARN" and rep.summary["changed"] == 8


def test_missing_blender_gives_guidance(tmp_path, cfg):
    cfg.bake.blender = "blender-definitely-not-installed-xyz"
    with pytest.raises(RuntimeError, match="Blender not found"):
        bake.bake_blend(tmp_path / "x.blend", tmp_path / "o.png", cfg)
