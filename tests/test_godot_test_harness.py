"""Exercise Godot automation without requiring an engine installation."""
from pathlib import Path
import sys
import tempfile
import unittest

from ai_tools.godot_test_harness import inspect_project, launch, project_entry, structured_result


class GodotHarnessTests(unittest.TestCase):
    def test_inspection_does_not_launch_engine(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "project.godot").write_text(
                '[application]\nconfig/name="Test Game"\nrun/main_scene="res://game.tscn"\n')
            (root / "export_presets.cfg").write_text(
                '[preset.0]\nname="Desktop"\n[preset.0.options]\nname="Not a preset"\n')
            self.assertEqual(inspect_project(root), {
                "name": "Test Game", "mainScene": "res://game.tscn",
                "version": None, "exportPresets": ["Desktop"],
            })

    def test_scan_fails_on_early_engine_error_even_with_zero_exit(self):
        command = [sys.executable, "-c",
                   "print('SCRIPT ERROR: Parse Error'); print('x' * 30000)"]
        result = launch(command, Path.cwd(), 10)
        self.assertEqual(result["exitCode"], 0)
        self.assertFalse(result["passed"])
        self.assertEqual(result["engineErrors"], ["SCRIPT ERROR: Parse Error"])
        self.assertEqual(len(result["stdout"]), 20_000)

    def test_pass_summary_does_not_count_as_failure(self):
        result = launch([sys.executable, "-c", "print('172 assertions, 0 failures')"], Path.cwd(), 10)
        self.assertTrue(result["passed"])

    def test_exact_expected_error_must_occur_the_expected_number_of_times(self):
        line = "ERROR: deliberately corrupt fixture"
        command = [sys.executable, "-c", f"print({line!r}); print({line!r})"]
        correct = launch(command, Path.cwd(), 10, [line, line])
        too_few = launch(command, Path.cwd(), 10, [line])
        too_many = launch(command, Path.cwd(), 10, [line, line, line])
        self.assertTrue(correct["passed"])
        self.assertEqual(correct["expectedEngineErrors"], [line, line])
        self.assertFalse(too_few["passed"])
        self.assertEqual(too_few["engineErrors"], [line])
        self.assertFalse(too_many["passed"])
        self.assertEqual(too_many["missingExpectedEngineErrors"], [line])

    def test_structured_result_requires_one_object(self):
        self.assertEqual(structured_result('startup log\nGODOT_RESULT {"count":2}\n'), {"count": 2})
        for output in ("ordinary log", "GODOT_RESULT [1]", "GODOT_RESULT {}\nGODOT_RESULT {}"):
            with self.subTest(output=output), self.assertRaises(ValueError):
                structured_result(output)

    def test_timeout_is_failure(self):
        result = launch([sys.executable, "-c", "import time; time.sleep(10)"], Path.cwd(), 1)
        self.assertTrue(result["timedOut"])
        self.assertFalse(result["passed"])

    def test_entry_cannot_escape_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            outside = root / "outside.gd"
            inside = root / "game"
            outside.touch()
            inside.mkdir()
            (inside / "inside.gd").touch()
            self.assertEqual(project_entry(inside, "res://inside.gd", (".gd",)), "res://inside.gd")
            with self.assertRaises(ValueError):
                project_entry(inside, "../outside.gd", (".gd",))
