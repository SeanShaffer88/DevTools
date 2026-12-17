import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ctxdrop_recipe
import project_desk


@unittest.skipUnless(shutil.which("git"), "Git is required")
class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)
        self.root = self.parent / "CtxDrop with spaces"
        self.root.mkdir()
        self.git("init", "-q", "--template=")
        project = self.root / ctxdrop_recipe.TEST_PROJECT
        project.parent.mkdir(parents=True)
        project.write_text("<Project/>", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "Synthetic fixture")
        self.sha = self.git("rev-parse", "HEAD").strip()
        self.log = self.parent / "test.log"

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.root), "-c", "user.name=Fixture",
             "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
             "-c", f"core.hooksPath={self.parent / 'no-hooks'}", *args], text=True,
        )

    def invoke(self, *options, sha=None, repo=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = project_desk.main([
                "ctxdrop-check", "--repo", str(repo or self.root),
                "--expected-sha", sha or self.sha, *options,
            ])
        return code, out.getvalue(), err.getvalue()

    def test_plan_uses_fixed_commands_and_does_not_run_or_create_log(self):
        runner = ctxdrop_recipe._load_gaterunner()
        with patch.object(runner, "_run_one") as execute:
            code, out, err = self.invoke("--dry-run")
        execute.assert_not_called()
        self.assertEqual((code, err), (0, ""))
        plan = json.loads(out)
        self.assertEqual((plan["commit"], plan["status"]), (self.sha, "plan"))
        self.assertEqual(plan["steps"][1]["command"][:3], ["dotnet", "test", ctxdrop_recipe.TEST_PROJECT])
        self.assertTrue(plan["manual"].startswith("Not run"))
        self.assertFalse(self.log.exists())

    def test_invalid_and_wrong_commit_are_refused(self):
        self.assertIn("full 40-character", self.invoke("--dry-run", sha=self.sha[:7])[2])
        code, _, err = self.invoke("--dry-run", sha="a" * 40)
        self.assertEqual(code, 2)
        self.assertIn("does not match", err)

    def test_dirty_and_nested_checkout_are_refused(self):
        code, _, err = self.invoke("--dry-run", repo=self.root / "tests")
        self.assertEqual(code, 2)
        self.assertIn("root", err)
        (self.root / "extra.txt").touch()
        code, _, err = self.invoke("--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("checkout has changes", err)

    def test_dry_run_does_not_follow_git_environment_overrides(self):
        with patch.dict(os.environ, {"GIT_DIR": str(self.parent / "no-such-repo")}):
            code, out, err = self.invoke("--dry-run")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["commit"], self.sha)

    def test_checkout_with_an_external_git_filter_is_refused(self):
        self.git("config", "filter.fixture.clean", "fixture-command")
        code, _, err = self.invoke("--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("external Git filter", err)

    def test_dry_run_refuses_log(self):
        self.assertEqual(self.invoke("--dry-run", "--log", str(self.log))[0], 2)
        self.assertFalse(self.log.exists())

    @unittest.skipUnless(sys.platform == "win32", "Windows recipe execution")
    def test_failed_required_step_skips_suite_and_keeps_log_local(self):
        runner = ctxdrop_recipe._load_gaterunner()

        def fail(step, cwd, trace):
            self.assertEqual(cwd, self.root.resolve())
            trace.write("fixture detail stays in log\n")
            return "FAIL", 0.01

        with patch.object(runner, "_run_one", side_effect=fail) as execute:
            code, out, err = self.invoke("--log", str(self.log))
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(execute.call_count, 1)
        summary = json.loads(out)
        self.assertEqual(summary["status"], "failed")
        self.assertEqual([s["result"] for s in summary["steps"]], ["FAIL", "SKIP"])
        self.assertNotIn("fixture detail", out)
        self.assertIn("fixture detail", self.log.read_text(encoding="utf-8"))

    @unittest.skipUnless(sys.platform == "win32", "Windows recipe execution")
    def test_never_overwrites_a_log_or_writes_it_in_checkout(self):
        inside = self.root / "test.log"
        self.assertIn("outside", self.invoke("--log", str(inside))[2])
        self.assertFalse(inside.exists())
        self.log.write_text("keep", encoding="utf-8")
        self.assertIn("exists", self.invoke("--log", str(self.log))[2])
        self.assertEqual(self.log.read_text(encoding="utf-8"), "keep")

    @unittest.skipUnless(sys.platform == "win32", "Windows recipe execution")
    def test_worktree_changed_during_run_invalidates_evidence(self):
        runner = ctxdrop_recipe._load_gaterunner()

        def change(step, cwd, trace):
            (self.root / "changed").touch()
            return "PASS", 0.01

        with patch.object(runner, "_run_one", side_effect=change):
            code, out, _ = self.invoke("--log", str(self.log))
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["status"], "invalidated")
