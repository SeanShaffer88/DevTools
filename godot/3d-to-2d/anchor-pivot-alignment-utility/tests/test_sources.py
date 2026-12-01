"""Input discovery: folders, strips, grids, named pairs and config files."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from helpers import make_frame, make_strip, write_strip

from anchorpivot.image import RGBAImage
from anchorpivot.pngio import save_image
from anchorpivot.sources import (
    HAVE_TOML,
    SourceError,
    detect_grid,
    discover,
    load_project_config,
    looks_like_sheet,
    natural_key,
    sibling_cell_hint,
    slice_sheet,
)


def grid_sheet(cols: int, rows: int, cell=(16, 16)) -> RGBAImage:
    sheet = RGBAImage.new(cell[0] * cols, cell[1] * rows)
    for r in range(rows):
        for c in range(cols):
            # a blob well inside each cell, so cell boundaries stay empty
            sheet.fill_rect(c * cell[0] + 4, r * cell[1] + 3, 8, 10, (10, 200, 10, 255))
    return sheet


class NaturalSortTests(unittest.TestCase):
    def test_numeric_aware(self):
        names = ["f10.png", "f2.png", "f1.png", "f20.png"]
        self.assertEqual(sorted(names, key=natural_key), ["f1.png", "f2.png", "f10.png", "f20.png"])


class GridDetectionTests(unittest.TestCase):
    def test_square_strip(self):
        strip = make_strip([make_frame((32, 32), ground=24) for _ in range(5)])
        self.assertEqual(detect_grid(strip), (32, 32))
        self.assertTrue(looks_like_sheet(strip))

    def test_single_frame_is_not_a_sheet(self):
        self.assertFalse(looks_like_sheet(make_frame((32, 32))))
        self.assertFalse(looks_like_sheet(make_frame((40, 32))))

    def test_frame_hint_wins(self):
        strip = make_strip([make_frame((20, 30), ground=20, width=4, height=10, center_x=10) for _ in range(4)])
        self.assertEqual(detect_grid(strip, hint_frames=4), (20, 30))

    def test_non_square_cells_from_structure(self):
        strip = make_strip([make_frame((20, 30), ground=20, width=4, height=10, center_x=10) for _ in range(4)])
        self.assertEqual(detect_grid(strip), (20, 30))

    def test_two_dimensional_grid(self):
        self.assertEqual(detect_grid(grid_sheet(4, 3)), (16, 16))

    def test_ambiguous_strip_returns_none(self):
        # Solid bar, and not a whole number of square cells either: nothing
        # in the pixels says where one frame ends and the next begins.
        img = RGBAImage.new(100, 14)
        img.fill_rect(0, 0, 100, 14, (255, 0, 0, 255))
        self.assertIsNone(detect_grid(img))
        self.assertFalse(looks_like_sheet(img))

    def test_sibling_hint_rescues_a_tight_sheet(self):
        loose = make_strip([make_frame((24, 20), ground=16, width=6, height=12, center_x=12) for _ in range(3)])
        self.assertEqual(detect_grid(loose), (24, 20))
        tight = RGBAImage.new(96, 20)
        for i in range(4):  # art runs right up to each cell edge
            tight.fill_rect(i * 24, 2, 24, 16, (0, 0, 255, 255))
        self.assertIsNone(detect_grid(tight))
        self.assertEqual(sibling_cell_hint(tight, [loose, tight]), (24, 20))

    def test_slice_sheet_drops_the_empty_tail(self):
        sheet = grid_sheet(4, 2)
        sheet.fill_rect(48, 16, 16, 16, (0, 0, 0, 0))  # blank the last cell
        for x in range(48, 64):
            for y in range(16, 32):
                sheet.set_pixel(x, y, (0, 0, 0, 0))
        anim = slice_sheet(Path("sheet.png"), sheet, name="a", frame_size=(16, 16))
        self.assertEqual(len(anim.frames), 7)

    def test_grid_option_must_divide_evenly(self):
        with self.assertRaises(SourceError):
            slice_sheet(Path("s.png"), grid_sheet(4, 3), name="a", grid=(5, 3))


class DiscoverTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_folder_of_loose_frames_is_one_animation(self):
        folder = self.tmp / "walk"
        folder.mkdir()
        for i in (0, 1, 2, 10):  # out of lexical order on purpose
            save_image(folder / f"walk_{i}.png", make_frame(ground=24))
        project = discover([str(folder)])
        self.assertEqual([a.name for a in project.animations], ["walk"])
        anim = project.animations[0]
        self.assertEqual([f.path.name for f in anim.frames], ["walk_0.png", "walk_1.png", "walk_2.png", "walk_10.png"])

    def test_mixed_folder_with_strips_subfolders_and_loose_frames(self):
        root = self.tmp / "hero"
        root.mkdir()
        write_strip(root / "idle.png", [make_frame(ground=24) for _ in range(4)])
        sub = root / "attack"
        sub.mkdir()
        for i in range(3):
            save_image(sub / f"attack_{i:02d}.png", make_frame(ground=25))
        for i in range(2):
            save_image(root / f"hurt_{i}.png", make_frame(ground=23))
        project = discover([str(root)])
        self.assertEqual(sorted(a.name for a in project.animations), ["attack", "hurt", "idle"])
        by_name = {a.name: a for a in project.animations}
        self.assertEqual(by_name["idle"].kind, "sheet")
        self.assertEqual(by_name["idle"].frame_count, 4)
        self.assertEqual(by_name["attack"].frame_count, 3)
        self.assertEqual(by_name["hurt"].frame_count, 2)
        self.assertEqual(project.name, "hero")

    def test_named_inputs(self):
        write_strip(self.tmp / "a.png", [make_frame(ground=24) for _ in range(3)])
        project = discover([], named=[f"swing={self.tmp / 'a.png'}"])
        self.assertEqual([a.name for a in project.animations], ["swing"])
        self.assertEqual(project.animations[0].frame_count, 3)

    def test_ambiguous_strip_is_a_clean_error(self):
        img = RGBAImage.new(100, 14)
        img.fill_rect(0, 0, 100, 14, (255, 0, 0, 255))
        save_image(self.tmp / "bar.png", img)
        with self.assertRaises(SourceError) as ctx:
            discover([str(self.tmp)])
        self.assertIn("--frame-size", str(ctx.exception))
        project = discover([str(self.tmp)], frame_size=(20, 14))
        self.assertEqual(project.animations[0].frame_count, 5)

    def test_explicit_frame_size_does_not_split_single_frames(self):
        folder = self.tmp / "loose"
        folder.mkdir()
        for i in range(3):
            save_image(folder / f"idle_{i}.png", make_frame((32, 32), ground=24))
        project = discover([str(folder)], frame_size=(32, 32))
        self.assertEqual(project.animations[0].frame_count, 3)

    def test_sidecar_restores_cell_size_fps_and_loop(self):
        sheets = self.tmp / "sheets"
        sheets.mkdir()
        write_strip(sheets / "idle.png", [make_frame((10, 12), ground=10, width=10, height=10, center_x=5) for _ in range(4)])
        (sheets / ".anchorpivot.json").write_text(
            json.dumps(
                {
                    "format": "anchor-pivot/sheets/1",
                    "canvas": [10, 12],
                    "pivot": [5, 10],
                    "sheets": {
                        "idle.png": {"animation": "idle", "frame_size": [10, 12], "frames": 4, "fps": 24.0, "loop": False}
                    },
                }
            )
        )
        project = discover([str(sheets)])
        anim = project.animations[0]
        self.assertEqual(anim.name, "idle")
        self.assertEqual(anim.frame_count, 4)
        self.assertEqual(anim.fps, 24.0)
        self.assertFalse(anim.loop)
        self.assertTrue(anim.trimmed)

    def test_missing_path_raises(self):
        with self.assertRaises(SourceError):
            discover([str(self.tmp / "ghost")])


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        (self.tmp / "art").mkdir()
        write_strip(self.tmp / "art" / "idle.png", [make_frame(ground=24) for _ in range(4)])
        folder = self.tmp / "art" / "walk"
        folder.mkdir()
        for i in range(2):
            save_image(folder / f"walk_{i}.png", make_frame(ground=22))

    def tearDown(self):
        self._tmp.cleanup()

    def test_json_config(self):
        path = self.tmp / "anchorpivot.json"
        path.write_text(
            json.dumps(
                {
                    "name": "hero",
                    "root": "art",
                    "settings": {"anchor": "feet", "padding": 2},
                    "animations": [
                        {"name": "idle", "sheet": "idle.png", "frame_size": [32, 32], "fps": 12, "loop": True},
                        {"name": "walk", "frames": "walk", "fps": 8, "loop": False},
                    ],
                }
            )
        )
        project, settings = load_project_config(path)
        self.assertEqual(project.name, "hero")
        self.assertEqual([a.name for a in project.animations], ["idle", "walk"])
        self.assertEqual(project.animations[0].frame_count, 4)
        self.assertEqual(project.animations[1].frame_count, 2)
        self.assertEqual(project.animations[1].fps, 8)
        self.assertFalse(project.animations[1].loop)
        self.assertEqual(settings["padding"], 2)

    @unittest.skipUnless(HAVE_TOML, "no TOML parser (Python < 3.11 without tomli)")
    def test_toml_config(self):
        path = self.tmp / "anchorpivot.toml"
        path.write_text(
            'name = "hero"\n'
            'root = "art"\n\n'
            "[settings]\n"
            'anchor = "feet"\n\n'
            "[[animations]]\n"
            'name = "idle"\n'
            'sheet = "idle.png"\n'
            "frame_size = [32, 32]\n"
            "fps = 12\n"
        )
        project, settings = load_project_config(path)
        self.assertEqual(project.name, "hero")
        self.assertEqual(project.animations[0].frame_count, 4)
        self.assertEqual(settings["anchor"], "feet")

    def test_unknown_config_entry_errors(self):
        path = self.tmp / "bad.json"
        path.write_text(json.dumps({"animations": [{"name": "nope", "sheet": "missing.png"}]}))
        with self.assertRaises(SourceError):
            load_project_config(path)


if __name__ == "__main__":
    unittest.main()
