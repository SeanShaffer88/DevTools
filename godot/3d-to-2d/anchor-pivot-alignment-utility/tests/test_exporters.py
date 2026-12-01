"""Manifest / Godot / HTML emission."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import make_frame, project_from_images

from anchorpivot.bake import BakeOptions, bake
from anchorpivot.exporters import write_gdscript, write_godot_addon, write_html_report, write_manifest, write_sprite_frames
from anchorpivot.exporters.godot_tres import sanity_check_margins
from anchorpivot.exporters.json_manifest import build_manifest
from anchorpivot.layout import LayoutOptions
from anchorpivot.pipeline import analyze
from anchorpivot.solver import SolveOptions

RECT = re.compile(r"Rect2\(([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\)")


def parse_tres(text: str):
    ext = re.findall(r"\[ext_resource type=\"Texture2D\" path=\"([^\"]+)\" id=\"([^\"]+)\"\]", text)
    subs = re.findall(r"\[sub_resource type=\"AtlasTexture\" id=\"([^\"]+)\"\]\n((?:[a-z_]+ = .*\n)+)", text)
    header = re.search(r"\[gd_resource type=\"SpriteFrames\" load_steps=(\d+) format=3\]", text)
    anims = re.findall(r"\"name\": &\"([^\"]+)\"", text)
    return ext, subs, int(header.group(1)) if header else -1, anims


class ExporterTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        anims = {
            "idle": [make_frame(ground=24) for _ in range(3)],
            "walk": [make_frame(ground=21, center_x=18.0) for _ in range(4)],
        }
        self.project = project_from_images(anims, self.tmp / "raw")
        self.result = analyze(
            self.project,
            solve_options=SolveOptions(reference_anim="idle"),
            layout_options=LayoutOptions(pivot_at="content"),
        )

    def tearDown(self):
        self._tmp.cleanup()

    # ------------------------------------------------------------- manifest
    def test_manifest_round_trips(self):
        manifest = build_manifest(self.project, self.result.solution, self.result.layout, issues=self.result.issues)
        path = write_manifest(self.tmp / "m.json", manifest)
        data = json.loads(path.read_text())
        self.assertEqual(data["format"], "anchor-pivot/1")
        self.assertEqual(data["project"], "test")
        self.assertEqual({a["name"] for a in data["animations"]}, {"idle", "walk"})
        walk = next(a for a in data["animations"] if a["name"] == "walk")
        self.assertEqual(len(walk["frames"]), 4)
        frame = walk["frames"][0]
        for key in ("anchor", "offset", "sprite_offset", "metrics", "placement"):
            self.assertIn(key, frame)
        self.assertEqual(data["layout"]["canvas"], [self.result.layout.width, self.result.layout.height])
        self.assertIn("usage", data)

    # ------------------------------------------------------------- gdscript
    def test_gdscript_contents(self):
        path = write_gdscript(self.tmp / "p.gd", self.result.solution, self.result.layout)
        text = path.read_text()
        self.assertIn("class_name TestPivots", text)
        self.assertIn("const CANVAS := Vector2i(", text)
        self.assertIn('&"walk": PackedVector2Array([Vector2(', text)
        self.assertIn("static func frame_offset(", text)
        self.assertEqual(text.count("PackedVector2Array"), 4)  # 2 animations + 2 in the accessor

        baked_text = write_gdscript(self.tmp / "b.gd", self.result.solution, self.result.layout, baked=True).read_text()
        self.assertIn("const BAKED := true", baked_text)
        self.assertIn("const SPRITE_OFFSETS := {}", baked_text)

    # ----------------------------------------------------------------- tres
    def test_margin_tres_keeps_every_frame_inside_the_canvas(self):
        path = write_sprite_frames(
            self.tmp / "frames.tres",
            self.project,
            self.result.solution,
            self.result.layout,
            mode="margin",
            res_root="res://art/hero",
            cache=self.result.cache,
        )
        text = path.read_text()
        ext, subs, load_steps, anims = parse_tres(text)
        self.assertEqual(len(ext), 2, "one texture per source sheet")
        self.assertTrue(all(p.startswith("res://art/hero/") for p, _ in ext))
        self.assertEqual(len(subs), 7)
        self.assertEqual(load_steps, len(ext) + len(subs) + 1)
        self.assertEqual(anims, ["idle", "walk"])

        canvas = (self.result.layout.width, self.result.layout.height)
        for _sid, body in subs:
            region = RECT.search(body.split("region = ")[1])
            margin = RECT.search(body.split("margin = ")[1])
            rx, ry, rw, rh = (float(v) for v in region.groups())
            mx, my, mw, mh = (float(v) for v in margin.groups())
            self.assertGreaterEqual(mx, 0)
            self.assertGreaterEqual(my, 0)
            # the re-padded texture is exactly the shared canvas
            self.assertAlmostEqual(rw + mw, canvas[0])
            self.assertAlmostEqual(rh + mh, canvas[1])
            self.assertLessEqual(mx + rw, canvas[0])
            self.assertLessEqual(my + rh, canvas[1])
        self.assertEqual(sanity_check_margins(self.result.layout, self.result.solution), [])

    def test_margin_tres_aligns_the_feet(self):
        """The margin flavour must reproduce what baking does, without pixels."""
        text = write_sprite_frames(
            self.tmp / "frames.tres",
            self.project,
            self.result.solution,
            self.result.layout,
            mode="margin",
            cache=self.result.cache,
        ).read_text()
        _ext, subs, _steps, _anims = parse_tres(text)
        bottoms = set()
        for _sid, body in subs:
            region = RECT.search(body.split("region = ")[1])
            margin = RECT.search(body.split("margin = ")[1])
            _rx, _ry, _rw, rh = (float(v) for v in region.groups())
            _mx, my, _mw, _mh = (float(v) for v in margin.groups())
            bottoms.add(my + rh)
        self.assertEqual(len(bottoms), 1, f"all frames must share one bottom edge, got {bottoms}")

    def test_baked_tres_points_at_the_baked_sheets(self):
        out = self.tmp / "out"
        baked = bake(self.project, self.result.solution, self.result.layout, out, options=BakeOptions(), cache=self.result.cache)
        path = write_sprite_frames(
            out / "frames.tres",
            self.project,
            self.result.solution,
            self.result.layout,
            mode="baked",
            bake_result=baked,
            res_root="res://art",
            out_dir=out,
        )
        ext, subs, load_steps, anims = parse_tres(path.read_text())
        self.assertEqual({p for p, _ in ext}, {"res://art/sheets/idle.png", "res://art/sheets/walk.png"})
        self.assertEqual(len(subs), 7)
        self.assertEqual(load_steps, len(ext) + len(subs) + 1)
        self.assertNotIn("margin = ", path.read_text(), "baked cells need no margin")

    # ----------------------------------------------------------------- html
    def test_html_report_is_self_contained(self):
        path = write_html_report(
            self.tmp / "r.html", self.project, self.result.solution, self.result.layout, self.result.issues, cache=self.result.cache
        )
        text = path.read_text()
        self.assertIn("<title>Anchor &amp; Pivot report</title>", text)
        self.assertIn("data:image/png;base64,", text)
        self.assertNotIn("/*__DATA__*/", text)
        payload = text.split("const DATA = ", 1)[1].split(";\nconst $", 1)[0]
        data = json.loads(payload)
        self.assertEqual(len(data["animations"]), 2)
        self.assertEqual(len(data["animations"][0]["frames"]) + len(data["animations"][1]["frames"]), 7)
        self.assertIn("images", data)

    def test_godot_addon_files(self):
        files = write_godot_addon(self.tmp / "addons" / "anchor_pivot")
        names = {f.name for f in files}
        self.assertEqual(names, {"plugin.cfg", "plugin.gd", "anchor_pivot_sprite_2d.gd", "README.md"})
        sprite = (self.tmp / "addons" / "anchor_pivot" / "anchor_pivot_sprite_2d.gd").read_text()
        self.assertIn("class_name AnchorPivotSprite2D", sprite)
        self.assertIn("extends AnimatedSprite2D", sprite)
        self.assertNotIn("\t ", sprite, "GDScript indentation must stay tabs")


if __name__ == "__main__":
    unittest.main()
