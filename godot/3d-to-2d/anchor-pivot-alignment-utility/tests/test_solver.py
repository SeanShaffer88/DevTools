"""The alignment solver: the behaviour this whole tool exists for."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from helpers import make_frame, project_from_images

from anchorpivot import stats
from anchorpivot.diagnostics import Thresholds, build_issues
from anchorpivot.measure import MeasureOptions
from anchorpivot.pipeline import measure_project
from anchorpivot.solver import SolveOptions, solve


def build(images_by_anim, tmp: Path):
    project = project_from_images(images_by_anim, tmp)
    metrics = measure_project(project, MeasureOptions())
    return project, metrics


class StatsTests(unittest.TestCase):
    def test_contact_level_ignores_a_single_deep_frame(self):
        values = [30.0] * 7 + [35.0]
        self.assertEqual(stats.contact_level(values, 1.5), 30.0)

    def test_contact_level_finds_the_floor_of_a_jump(self):
        grounded = [40.0, 40.0, 39.5, 40.0]
        airborne = [20.0, 12.0, 8.0, 12.0, 20.0, 30.0]
        self.assertAlmostEqual(stats.contact_level(grounded + airborne, 1.5), 40.0)

    def test_weighted_median_returns_a_real_value(self):
        self.assertEqual(stats.weighted_median([23, 26, 27, 30], [10, 8, 4, 8]), 26)

    def test_monotonic_detection(self):
        total, frac = stats.monotonic_fraction([0, 1, 2, 3, 4])
        self.assertEqual(total, 4)
        self.assertEqual(frac, 1.0)
        _total, frac = stats.monotonic_fraction([0, 1, 0, 1, 0])
        self.assertEqual(frac, 0.5)


class SolverTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_sheets_rendered_at_different_heights_are_brought_together(self):
        """idle at ground 24, walk 3 px high, attack 2 px low -> all equal after."""
        anims = {
            "idle": [make_frame(ground=24) for _ in range(6)],
            "walk": [make_frame(ground=21) for _ in range(6)],
            "attack": [make_frame(ground=26) for _ in range(6)],
        }
        project, metrics = build(anims, self.tmp)
        solution = solve(project, metrics, SolveOptions(reference_anim="idle"))

        self.assertEqual(solution.canonical[1], 8.0)  # 24 - 32/2
        self.assertAlmostEqual(solution.animation("walk").offset[1], 3.0)
        self.assertAlmostEqual(solution.animation("attack").offset[1], -2.0)
        self.assertAlmostEqual(solution.animation("idle").offset[1], 0.0)
        self.assertAlmostEqual(solution.cross["ground_spread_before"], 5.0)
        self.assertAlmostEqual(solution.cross["ground_spread_after"], 0.0)
        for anim in solution.animations:
            for frame in anim.frames:
                self.assertAlmostEqual(frame.aligned_rel[1], solution.canonical[1])

    def test_canvas_size_differences_are_not_treated_as_misalignment(self):
        anims = {
            "idle": [make_frame((32, 32), ground=24) for _ in range(4)],
            "big": [make_frame((48, 48), ground=32, center_x=24.0) for _ in range(4)],
        }
        project, metrics = build(anims, self.tmp)
        solution = solve(project, metrics, SolveOptions(reference_anim="idle"))
        # ground 24 of a 32 canvas and ground 32 of a 48 canvas are both +8 from the centre.
        self.assertAlmostEqual(solution.cross["ground_spread_before"], 0.0)
        self.assertAlmostEqual(solution.animation("big").offset[1], 0.0)

    def test_per_frame_jitter_is_flattened_but_real_motion_is_kept(self):
        jitter = {"idle": [make_frame(ground=24 + (i % 2)) for i in range(8)]}
        project, metrics = build(jitter, self.tmp)
        solution = solve(project, metrics, SolveOptions())
        idle = solution.animation("idle")
        self.assertEqual(idle.policy[1], "flatten")
        self.assertAlmostEqual(idle.after["hop"], 0.0)

        jump_heights = [24, 24, 18, 12, 8, 12, 18, 24, 24]
        jump = {"jump": [make_frame(ground=g) for g in jump_heights]}
        project, metrics = build(jump, self.tmp)
        solution = solve(project, metrics, SolveOptions())
        anim = solution.animation("jump")
        self.assertEqual(anim.policy[1], "preserve", "a 16 px arc is animation, not error")
        self.assertAlmostEqual(anim.after["hop"], 16.0)
        offsets = {f.offset for f in anim.frames}
        self.assertEqual(len(offsets), 1, "rigid: one shift for the whole animation")

    def test_ground_is_the_floor_not_the_average_of_a_jump(self):
        heights = [24, 24, 16, 10, 16, 24]
        project, metrics = build({"jump": [make_frame(ground=g) for g in heights]}, self.tmp)
        solution = solve(project, metrics, SolveOptions())
        self.assertAlmostEqual(solution.animation("jump").ground_rel, 8.0)

    def test_root_motion_is_detected_and_can_be_removed(self):
        frames = [make_frame(center_x=12.0 + i) for i in range(8)]
        project, metrics = build({"walk": frames}, self.tmp)

        solution = solve(project, metrics, SolveOptions())
        walk = solution.animation("walk")
        self.assertEqual(walk.policy[0], "preserve")
        self.assertAlmostEqual(walk.root_motion["x_total"], 7.0)
        self.assertEqual(walk.root_motion["x_monotonic"], 1.0)
        self.assertAlmostEqual(walk.after["drift"], 7.0)

        pinned = solve(project, metrics, SolveOptions(remove_root_motion=True))
        self.assertEqual(pinned.animation("walk").policy[0], "flatten")
        self.assertAlmostEqual(pinned.animation("walk").after["drift"], 0.0)

    def test_outlier_frame_is_flagged_and_held(self):
        frames = [make_frame(ground=24) for _ in range(6)]
        frames[3] = make_frame(ground=24, speck=(29, 29))  # FX spark below the feet
        project, metrics = build({"idle": frames}, self.tmp)
        solution = solve(project, metrics, SolveOptions())
        anim = solution.animation("idle")
        odd = anim.frames[3]
        self.assertIn("outlier", odd.flags)
        self.assertIn("held", odd.flags)
        self.assertAlmostEqual(odd.offset[1], anim.offset[1], msg="held frames keep the animation shift")
        self.assertAlmostEqual(anim.ground_rel, 8.0, msg="one stray frame must not define the floor")

        forced = solve(project, metrics, SolveOptions(mode="per-frame"))
        self.assertNotAlmostEqual(forced.animation("idle").frames[3].offset[1], 0.0)

    def test_axes_can_be_restricted(self):
        anims = {"idle": [make_frame(ground=24, center_x=16.0) for _ in range(4)],
                 "walk": [make_frame(ground=20, center_x=12.0) for _ in range(4)]}
        project, metrics = build(anims, self.tmp)
        solution = solve(project, metrics, SolveOptions(axes="y", reference_anim="idle"))
        walk = solution.animation("walk")
        self.assertEqual(walk.policy[0], "off")
        self.assertAlmostEqual(walk.offset[0], 0.0)
        self.assertAlmostEqual(walk.offset[1], 4.0)

    def test_empty_frames_survive(self):
        from anchorpivot.image import RGBAImage

        frames = [make_frame(ground=24), RGBAImage.new(32, 32), make_frame(ground=24)]
        project, metrics = build({"idle": frames}, self.tmp)
        solution = solve(project, metrics, SolveOptions())
        blank = solution.animation("idle").frames[1]
        self.assertIn("empty", blank.flags)
        self.assertAlmostEqual(blank.offset[1], solution.animation("idle").offset[1])

    def test_fixed_and_explicit_canonical(self):
        anims = {"idle": [make_frame(ground=24) for _ in range(3)]}
        project, metrics = build(anims, self.tmp)
        solution = solve(project, metrics, SolveOptions(canonical=(0.0, 0.0)))
        self.assertEqual(solution.canonical, (0.0, 0.0))
        self.assertAlmostEqual(solution.animation("idle").offset[1], -8.0)

    def test_unknown_reference_is_an_error(self):
        project, metrics = build({"idle": [make_frame()]}, self.tmp)
        with self.assertRaises(ValueError):
            solve(project, metrics, SolveOptions(reference_anim="nope"))


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_misaligned_sheets_produce_a_warning(self):
        anims = {
            "idle": [make_frame(ground=24) for _ in range(4)],
            "walk": [make_frame(ground=20) for _ in range(4)],
        }
        project, metrics = build(anims, self.tmp)
        solution = solve(project, metrics, SolveOptions(reference_anim="idle"))
        issues = build_issues(solution, Thresholds())
        codes = {i.code for i in issues}
        self.assertIn("project.sheet_ground_mismatch", codes)
        self.assertIn("animation.sheet_offset", codes)
        self.assertTrue(any(i.level == "warn" for i in issues))

    def test_clean_project_has_no_warnings(self):
        anims = {
            "idle": [make_frame(ground=24) for _ in range(4)],
            "walk": [make_frame(ground=24) for _ in range(4)],
        }
        project, metrics = build(anims, self.tmp)
        solution = solve(project, metrics, SolveOptions(reference_anim="idle"))
        issues = build_issues(solution, Thresholds())
        self.assertEqual([i for i in issues if i.level != "info"], [])


if __name__ == "__main__":
    unittest.main()
