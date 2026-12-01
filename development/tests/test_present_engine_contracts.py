"""Boundary checks never execute an engine or touch an existing root."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
PWSH = shutil.which("pwsh")
ENGINE_RUNNERS = (
    ("Test-GodotToolbox.ps1", "GodotPath"),
    ("Test-BlenderGpuInterchange.ps1", "BlenderPath"),
)


@unittest.skipUnless(os.name == "nt" and PWSH, "Windows PowerShell 7 contract tests")
class PresentEngineContracts(unittest.TestCase):
    def test_ack_required_before_creation(self):
        for script, parameter in ENGINE_RUNNERS:
            with self.subTest(script=script), tempfile.TemporaryDirectory() as parent:
                root = Path(parent) / "proof"
                result = subprocess.run(
                    [PWSH, "-NoProfile", "-File", str(REPO / "development/samples" / script),
                     f"-{parameter}", "C:/missing/engine.exe", "-WorkRoot", str(root)],
                    capture_output=True, text=True, timeout=20,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("-AllowHostActions required", result.stderr)
                self.assertFalse(root.exists())

    def test_existing_root_preserved(self):
        for script, parameter in ENGINE_RUNNERS:
            with self.subTest(script=script), tempfile.TemporaryDirectory() as parent:
                root = Path(parent)
                sentinel = root / "proof.json"
                sentinel.write_bytes(b"original")
                result = subprocess.run(
                    [PWSH, "-NoProfile", "-File", str(REPO / "development/samples" / script),
                     f"-{parameter}", "C:/missing/engine.exe", "-WorkRoot", str(root),
                     "-AllowHostActions"],
                    capture_output=True, text=True, timeout=20,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("new external WorkRoot", result.stderr)
                self.assertEqual(sentinel.read_bytes(), b"original")
                self.assertEqual(list(root.iterdir()), [sentinel])


if __name__ == "__main__":
    unittest.main()
