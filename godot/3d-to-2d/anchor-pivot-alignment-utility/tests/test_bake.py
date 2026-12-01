"""Layout planning and pixel baking, including a round-trip stability check."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from helpers import make_frame, project_from_images

from anchorpivot.bake import BakeOptions, bake
from anchorpivot.layout import LayoutOptions, plan_layout
from anchorpivot.measure import MeasureOptions, measure_frame
from anchorpivot.pipeline import analyze, measure_project
from anchorpivot.pngio import load_image
from anchorpivot.solver import SolveOptions, solve
from anchorpivot.sources import discover


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        anims = {
            "idle": [make_frame(ground=24) for _ in range(4)],
            "walk": [make_frame(ground=21, center_x=18.0) for _ in range(4)],
        }
        self.project = project_from_images(anims, self.tmp)
        self.metrics = measure_project(self.project, MeasureOptions())
        self.solution = solve(self.project, self.metrics, SolveOptions(reference_anim="idle"))

    def tearDown(self):
        self._tmp.cleanup()

    def test_content_canvas_is_tight(self):
        layout = plan_layout(self.solution, LayoutOptions(pivot_at="content"))
        self.assertEqual((layout.width, layout.height), (6, 14))
        self.assertEqual(layout.pivot, (3.0, 14.0))
        self.assertTrue(layout.uniform)
        self.assertEqual(layout.clipped_frames, [])

    def test_padding_grows_the_canvas_on_every_side(self):
        layout = plan_layout(self.solution, LayoutOptions(pivot_at="content", padding=2))
        self.assertEqual((layout.width, layout.height), (10, 18))
        self.assertEqual(layout.pivot, (5.0, 16.0))

    def test_centered_pivot_mode(self):
        layout = plan_layout(self.solution, LayoutOptions(pivot_at="center"))
        self.assertTrue(layout.centered)
        self.assertEqual(layout.pivot, (layout.width / 2.0, layout.height / 2.0))
        self.assertEqual(layout.node_offset, (0.0, 0.0))
        self.assertEqual(layout.clipped_frames, [])

    def test_source_canvas_mode_keeps_input_size(self):
        layout = plan_layout(self.solution, LayoutOptions(canvas="source"))
        self.assertEqual(layout.canvas_for("idle"), (32, 32))
        self.assertEqual(layout.placement("walk", 0).dy, 3)

    def test_fixed_canvas_reports_clipping(self):
        layout = plan_layout(self.solution, LayoutOptions(canvas="4x4"))
        self.assertEqual((layout.width, layout.height), (4, 4))
        self.assertTrue(layout.clipped_frames)


class BakeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _build(self):
        anims = {
            "idle": [make_frame(ground=24, center_x=16.0) for _ in range(3)],
            "walk": [make_frame(ground=20, center_x=19.0) for _ in range(3)],
            "attack": [make_frame((48, 48), ground=40, center_x=20.0) for _ in range(3)],
        }
        project = project_from_images(anims, self.tmp / "raw")
        result = analyze(
            project,
            solve_options=SolveOptions(reference_anim="idle"),
            layout_options=LayoutOptions(pivot_at="content"),
        )
        return project, result

    def test_baked_sheets_put_every_foot_on_the_same_row(self):
        project, result = self._build()
        out = self.tmp / "out"
        baked = bake(project, result.solution, result.layout, out, options=BakeOptions(sheet="strip"), cache=result.cache)
        self.assertEqual(baked.clipped, 0)
        pivot_y = result.layout.pivot[1]
        canvas = (result.layout.width, result.layout.height)
        for anim in baked.animations:
            sheet = load_image(anim.sheet_path)
            self.assertEqual(sheet.width, canvas[0] * len(anim.frames))
            self.assertEqual(sheet.height, canvas[1])
            for frame in anim.frames:
                cell = sheet.crop(frame.cell.x0, frame.cell.y0, canvas[0], canvas[1])
                m = measure_frame(cell, MeasureOptions())
                self.assertAlmostEqual(m.ground, pivot_y, delta=0.5)
                self.assertAlmostEqual(m.foot_x, result.layout.pivot[0], delta=0.5)

    def test_bake_is_idempotent(self):
        """Re-running on baked output must find nothing left to fix."""
        project, result = self._build()
        out = self.tmp / "out"
        bake(project, result.solution, result.layout, out, options=BakeOptions(sheet="strip"), cache=result.cache)

        again = discover([str(out / "sheets")], frame_size=(result.layout.width, result.layout.height))
        second = analyze(again, layout_options=LayoutOptions(pivot_at="content"))
        self.assertLessEqual(second.solution.cross["ground_spread_before"], 0.001)
        self.assertLessEqual(second.solution.cross["anchor_x_spread_before"], 0.5)
        self.assertEqual((second.layout.width, second.layout.height), (result.layout.width, result.layout.height))

    def test_individual_frames_and_grid_packing(self):
        project, result = self._build()
        out = self.tmp / "out"
        baked = bake(
            project,
            result.solution,
            result.layout,
            out,
            options=BakeOptions(sheet="grid", columns=2, write_frames=True),
            cache=result.cache,
        )
        anim = baked.animation("idle")
        self.assertEqual((anim.columns, anim.rows), (2, 2))
        self.assertEqual(anim.sheet_size, (result.layout.width * 2, result.layout.height * 2))
        frame_files = sorted((out / "frames" / "idle").glob("*.png"))
        self.assertEqual(len(frame_files), 3)
        self.assertEqual(load_image(frame_files[0]).size, (result.layout.width, result.layout.height))

    def test_dry_run_writes_nothing(self):
        project, result = self._build()
        out = self.tmp / "dry"
        bake(project, result.solution, result.layout, out, options=BakeOptions(dry_run=True), cache=result.cache)
        self.assertFalse(out.exists() and any(out.rglob("*.png")))


if __name__ == "__main__":
    unittest.main()
