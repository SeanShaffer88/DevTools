"""Synthetic CLI tests: run with python -m unittest -v test_release_bin."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import release_bin


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ReleaseBinTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.baseline = self.root / "baseline"
        self.candidate = self.root / "candidate"
        for directory in (self.baseline, self.candidate):
            directory.mkdir()
            (directory / "same.txt").write_bytes(b"same")
        self.plan = self.root / "review.json"

    def cli(self, code, plan=None, candidate=None):
        cmd = [sys.executable, str(Path(__file__).with_name("project_desk.py")),
               "release-bin", "--baseline", str(self.baseline),
               "--candidate", str(candidate or self.candidate)]
        if plan is not None:
            self.plan.write_text(json.dumps(plan), encoding="utf8")
            cmd.extend(["--expectations", str(self.plan)])
        call = subprocess.run(cmd, text=True, capture_output=True, timeout=15)
        self.assertEqual(call.returncode, code, call.stdout + call.stderr)
        return json.loads(call.stdout)

    def test_identical(self):
        self.assertEqual(self.cli(0)["files"][0]["status"], "unchanged")

    def test_exact_and_unexpected_deltas(self):
        (self.baseline / "needed.dll").write_bytes(b"required")
        (self.candidate / "debug.pdb").write_bytes(b"debug")
        for directory, text in ((self.baseline, b"old"), (self.candidate, b"new")):
            (directory / "version.txt").write_bytes(text)
        plan = [{"path": "version.txt", "before": sha(b"old"), "after": sha(b"new")}]
        result = self.cli(1, plan)
        files = {f["path"]: (f["status"], f["expected"]) for f in result["files"]}
        self.assertEqual(files, {"needed.dll": ("missing", False),
                                 "debug.pdb": ("added", False),
                                 "version.txt": ("changed", True),
                                 "same.txt": ("unchanged", False)})
        plan.extend([{"path": "needed.dll", "before": sha(b"required"), "after": None},
                     {"path": "debug.pdb", "before": None, "after": sha(b"debug")}])
        self.cli(0, plan)
        (self.candidate / "version.txt").write_bytes(b"wrong")
        self.assertEqual(self.cli(1, plan)["unmatched_expectations"], ["version.txt"])

    def test_planned_file_missing_on_both_sides(self):
        plan = [{"path": "needed.dll", "before": None, "after": sha(b"required")}]
        self.assertEqual(self.cli(1, plan)["unmatched_expectations"], ["needed.dll"])

    def test_reject_case_unicode_and_type_aliases(self):
        for left, right in [("Config", "config"), ("caf\u00e9", "cafe\u0301")]:
            (self.baseline / left).write_bytes(b"a")
            (self.candidate / right).write_bytes(b"a")
            self.assertIn("collision", self.cli(2)["error"])
            (self.baseline / left).unlink()
            (self.candidate / right).unlink()
        (self.baseline / "nested").write_bytes(b"a")
        (self.candidate / "nested").mkdir()
        self.assertIn("collision", self.cli(2)["error"])

    def test_reject_invalid_plan(self):
        for path in ("../x", "foo:secret", "a\\b", "COM\u00b9.txt", "folder/a."):
            with self.subTest(path=path):
                self.cli(2, [{"path": path, "before": None, "after": sha(b"a")}])

    def test_reject_same_nested_empty_and_missing(self):
        self.cli(2, candidate=self.baseline)
        nested = self.baseline / "nested"
        nested.mkdir()
        self.cli(2, candidate=nested)
        self.cli(2, candidate=self.root / "absent")
        (self.candidate / "same.txt").unlink()
        self.cli(2)

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_junction_entry_and_prefix_rejected(self):
        linked = self.root / "linked"
        target = self.root / "target"
        target.mkdir()
        (target / "outside.txt").write_bytes(b"do not read")
        (target / "child").mkdir()
        command = ("New-Item -ItemType Junction -Path $env:BIN_TEST_LINK "
                   "-Target $env:BIN_TEST_TARGET -ErrorAction Stop | Out-Null")
        def junction(path):
            env = dict(os.environ, BIN_TEST_LINK=str(path), BIN_TEST_TARGET=str(target))
            subprocess.run(["powershell", "-NoProfile", "-Command", command],
                           env=env, capture_output=True, check=True, timeout=15)
            self.addCleanup(os.rmdir, path)

        junction(linked)
        self.assertIn("reparse point", self.cli(2, candidate=linked / "child")["error"])
        junction(self.candidate / "junction")
        self.assertIn("reparse point", self.cli(2)["error"])

    def test_budgets(self):
        old_bytes = release_bin.MAX_BYTES
        old_entries = release_bin.MAX_ENTRIES
        try:
            release_bin.MAX_BYTES = 1
            with self.assertRaisesRegex(ValueError, "byte limit"):
                release_bin.compare(self.baseline, self.candidate, None)
            release_bin.MAX_BYTES = old_bytes
            release_bin.MAX_ENTRIES = 0
            with self.assertRaisesRegex(ValueError, "entry or depth"):
                release_bin.compare(self.baseline, self.candidate, None)
        finally:
            release_bin.MAX_BYTES, release_bin.MAX_ENTRIES = old_bytes, old_entries


if __name__ == "__main__":
    unittest.main()
