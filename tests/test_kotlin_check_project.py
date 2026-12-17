"""CLI regression tests for the Kotlin Android project checker."""

import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "kotlin" / "tools" / "check-project.py"


class KotlinProjectCheckerCliTests(unittest.TestCase):
    def run_checker(self, *args):
        return subprocess.run(
            [sys.executable, str(CHECKER), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_help_shows_usage_without_treating_flag_as_project_path(self):
        result = self.run_checker("--help")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage:", result.stdout.lower())
        self.assertIn("project_root", result.stdout)

    def test_missing_project_root_is_a_clear_failure(self):
        result = self.run_checker("folder-that-does-not-exist")

        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL: project root not found:", result.stdout)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
