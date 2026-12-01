"""End-to-end CLI behaviour, including the CI exit codes."""

from __future__ import annotations

import io
import json
import contextlib
import tempfile
import unittest
from pathlib import Path

from helpers import make_frame, write_strip

from anchorpivot.cli import main


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.raw = self.tmp / "raw"
        self.raw.mkdir(parents=True)
        write_strip(self.raw / "idle.png", [make_frame(ground=24) for _ in range(4)])
        write_strip(self.raw / "walk.png", [make_frame(ground=21, center_x=17.0) for _ in range(6)])
        loose = self.raw / "attack"
        loose.mkdir()
        for i in range(3):
            from anchorpivot.pngio import save_image

            save_image(loose / f"attack_{i:02d}.png", make_frame(ground=26, center_x=15.0 + i))

    def tearDown(self):
        self._tmp.cleanup()

    def test_inspect_finds_the_misalignment(self):
        code, out, _err = run(["inspect", str(self.raw), "--frame-size", "32x32", "--no-color", "--reference", "idle"])
        self.assertEqual(code, 0, "inspect only fails on errors")
        self.assertIn("ground lines disagree", out)
        self.assertIn("idle", out)
        self.assertIn("walk", out)
        self.assertIn("attack", out)

    def test_doctor_fails_on_misaligned_sheets_and_passes_after_bake(self):
        code, out, _err = run(["doctor", str(self.raw), "--frame-size", "32x32", "--no-color", "--reference", "idle"])
        self.assertEqual(code, 1)
        self.assertIn("FAIL", out)

        out_dir = self.tmp / "build"
        code, _out, err = run(
            ["bake", str(self.raw), "-o", str(out_dir), "--frame-size", "32x32", "--reference", "idle", "-q", "--emit", "sheets,json"]
        )
        self.assertEqual(code, 0, err)
        sheets = sorted((out_dir / "sheets").glob("*.png"))
        self.assertEqual([p.name for p in sheets], ["attack.png", "idle.png", "walk.png"])

        code, out, _err = run(["doctor", str(out_dir / "sheets"), "--no-color"])
        self.assertEqual(code, 0, out)
        self.assertIn("PASS", out)

    def test_align_writes_offsets_without_touching_pixels(self):
        out_dir = self.tmp / "align"
        code, _out, err = run(
            ["align", str(self.raw), "-o", str(out_dir), "--frame-size", "32x32", "--reference", "idle", "-q", "--emit", "json,gd,tres,html,addon"]
        )
        self.assertEqual(code, 0, err)
        names = {p.name for p in out_dir.rglob("*") if p.is_file()}
        self.assertTrue({"raw_pivots.json", "raw_pivots.gd", "raw_frames.tres", "raw_report.html"} <= names, names)
        self.assertIn("anchor_pivot_sprite_2d.gd", names)
        self.assertFalse(list(out_dir.glob("sheets/*.png")), "align must not write images")

        data = json.loads((out_dir / "raw_pivots.json").read_text())
        walk = next(a for a in data["animations"] if a["name"] == "walk")
        self.assertAlmostEqual(walk["offset"][1], 3.0, places=3)
        for frame in walk["frames"]:
            self.assertAlmostEqual(frame["offset"][1], 3.0, places=3)

    def test_json_output_mode(self):
        code, out, _err = run(["inspect", str(self.raw), "--frame-size", "32x32", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["format"], "anchor-pivot/1")
        self.assertIn("issues", data)

    def test_strict_doctor_promotes_warnings(self):
        code, _out, _err = run(["doctor", str(self.raw), "--frame-size", "32x32", "--no-color", "--fail-on", "error"])
        self.assertEqual(code, 0)
        code, _out, _err = run(["doctor", str(self.raw), "--frame-size", "32x32", "--no-color", "--strict", "--fail-on", "error"])
        self.assertEqual(code, 1)

    def test_init_writes_a_config(self):
        code, out, _err = run(["init", str(self.tmp / "proj"), "--name", "hero", "--no-color"])
        self.assertEqual(code, 0)
        config = self.tmp / "proj" / "anchorpivot.toml"
        self.assertTrue(config.exists())
        self.assertIn('name = "hero"', config.read_text())
        self.assertIn("wrote", out)

    def test_config_file_drives_everything(self):
        config = self.tmp / "anchorpivot.json"
        config.write_text(
            json.dumps(
                {
                    "name": "hero",
                    "root": "raw",
                    "settings": {"anchor": "feet", "reference_anim": "idle", "mode": "auto"},
                    "animations": [
                        {"name": "idle", "sheet": "idle.png", "frame_size": [32, 32], "fps": 8},
                        {"name": "walk", "sheet": "walk.png", "frame_size": [32, 32], "fps": 12},
                        {"name": "attack", "frames": "attack", "loop": False},
                    ],
                }
            )
        )
        out_dir = self.tmp / "cfgbuild"
        code, _out, err = run(["bake", "-c", str(config), "-o", str(out_dir), "-q", "--emit", "sheets,json,tres"])
        self.assertEqual(code, 0, err)
        data = json.loads((out_dir / "hero_pivots.json").read_text())
        self.assertEqual(data["project"], "hero")
        self.assertEqual([a["name"] for a in data["animations"]], ["idle", "walk", "attack"])
        self.assertEqual([a["fps"] for a in data["animations"]], [8.0, 12.0, 10.0])
        self.assertFalse(data["animations"][2]["loop"])
        tres = (out_dir / "hero_frames.tres").read_text()
        self.assertIn('"speed": 8.0', tres)
        self.assertIn('"loop": false', tres)

    def test_missing_input_is_a_clean_error(self):
        code, _out, err = run(["inspect", str(self.tmp / "nope")])
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_no_inputs_is_a_clean_error(self):
        code, _out, err = run(["inspect"])
        self.assertEqual(code, 2)
        self.assertIn("nothing to do", err)


if __name__ == "__main__":
    unittest.main()
