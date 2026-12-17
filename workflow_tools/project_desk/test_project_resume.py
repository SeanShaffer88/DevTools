"""Exercise the Project Resume command through temporary Git checkouts."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import project_resume as resume


GIT = shutil.which("git")
MODULE = Path(resume.__file__).resolve()


@unittest.skipUnless(GIT, "Git is needed for integration checks")
class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="resume tests ")
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.repo = self.workspace / "selected checkout"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Synthetic Fixture")
        (self.repo / "document.txt").write_text("base text\n", encoding="utf-8")
        self.git("add", "--", "document.txt")
        self.git("commit", "-qm", "Baseline")

    def git(self, *args, check=True):
        return subprocess.run(
            [GIT, "-C", str(self.repo), *args], check=check, capture_output=True,
            env={key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")},
        )

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(MODULE), "resume", "--repo", str(self.repo), *args],
            capture_output=True, text=True,
        )

    def test_cli_reads_exact_commit_and_respects_limit(self):
        (self.repo / "document.txt").write_text("second version\n", encoding="utf-8")
        self.git("commit", "-qam", "Second commit")
        result = self.cli("--format", "json", "--commits", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        got = json.loads(result.stdout)
        head = self.git("rev-parse", "HEAD").stdout.decode().strip()
        self.assertEqual(got["head"], head)
        self.assertEqual(got["branch"], "main")
        self.assertTrue(got["changes"]["clean"])
        self.assertEqual(got["recent_commits"][0]["oid"], head[:12])
        self.assertEqual(got["recent_commits"][0]["subject"], "Second commit")
        self.assertEqual(len(got["recent_commits"]), 1)
        self.assertNotIn(str(self.repo), result.stdout)
        self.assertEqual(resume.snapshot(str(self.repo), commits=0)["recent_commits"], [])

    def test_safe_global_line_endings_keep_committed_crlf_clean(self):
        config_home = self.workspace / "synthetic-home"
        config_home.mkdir()
        (config_home / ".gitconfig").write_text("[core]\n\tautocrlf = true\n", encoding="utf-8")
        with patch.dict(os.environ, {"HOME": str(config_home), "USERPROFILE": str(config_home),
                                    "XDG_CONFIG_HOME": str(config_home)}):
            self.assertEqual(self.git("config", "--get", "core.autocrlf").stdout.strip(), b"true")
            (self.repo / "document.txt").write_bytes(b"line with CRLF\r\n")
            self.git("add", "--", "document.txt")
            self.git("commit", "-qm", "Commit CRLF fixture")
            self.assertTrue(resume.snapshot(str(self.repo), commits=0)["changes"]["clean"])

    def test_repo_filter_is_not_run(self):
        self.git("config", "filter.example.clean", "never-run-this-fixture")
        with self.assertRaisesRegex(resume.ResumeError, "external Git filter"):
            resume.snapshot(str(self.repo), commits=0)

    def test_renamed_file_and_untracked_folder_without_index_writes(self):
        self.git("mv", "document.txt", "renamed with spaces.txt")
        (self.repo / "renamed with spaces.txt").write_text("new text\n", encoding="utf-8")
        (self.repo / "scratch folder").mkdir()
        (self.repo / "scratch folder" / "local-private-name.txt").write_text("untouched", encoding="utf-8")
        ref = self.repo / ".git" / "refs" / "heads" / "main"
        index = self.repo / ".git" / "index"

        def fingerprint(path):
            return (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())

        before = (fingerprint(index), fingerprint(ref))
        result = self.cli("--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        status = json.loads(result.stdout)["changes"]
        self.assertEqual(
            status,
            {"clean": False, "staged": 1, "unstaged": 1, "untracked_entries": 1, "conflicted": 0},
        )
        self.assertEqual(before, (fingerprint(index), fingerprint(ref)))
        self.assertNotIn("local-private-name", result.stdout)

    def test_unborn_and_detached(self):
        unborn = self.workspace / "empty"
        unborn.mkdir()
        subprocess.run([GIT, "-C", str(unborn), "init", "-q", "-b", "main"], check=True)
        initial = resume.snapshot(str(unborn))
        self.assertEqual(initial["state"], "unborn")
        self.assertIsNone(initial["head"])
        self.assertEqual(initial["recent_commits"], [])
        self.git("checkout", "-q", "--detach")
        detached = resume.snapshot(str(self.repo))
        self.assertEqual(detached["state"], "detached")
        self.assertIsNone(detached["branch"])
        self.assertIsNotNone(detached["head"])

    def test_git_overrides_do_not_choose_another_checkout(self):
        head = self.git("rev-parse", "HEAD").stdout.decode().strip()
        with patch.dict(os.environ, {
            "GIT_DIR": str(self.workspace / "does not exist"),
            "GIT_WORK_TREE": str(self.workspace),
            "GIT_EXTERNAL_DIFF": "fixture-not-a-command",
        }):
            self.assertEqual(resume.snapshot(str(self.repo))["head"], head)

    def test_redaction_and_handoff_markdown(self):
        self.git(
            "commit", "--allow-empty", "-qm",
            r"Compare C:\Users\Private Person\capture.txt, with https://person:password@example.invalid/file",
        )
        handoff = self.workspace / "handoff.json"
        handoff.write_text(json.dumps({
            "last_verification": "Passed tests at /home/privateuser/lab.log; API_KEY=fixture-only-secret",
            "next_step": "Check [output](https://example.invalid/private)\n**before any decision**.",
        }), encoding="utf-8")
        result = self.cli("--handoff", str(handoff))
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("Private Person", "privateuser", "fixture-only-secret", "password@", "example.invalid"):
            self.assertNotIn(secret, result.stdout)
        self.assertIn("path omitted", result.stdout)
        self.assertIn("credential omitted", result.stdout)
        self.assertIn("Supplied handoff", result.stdout)
        self.assertNotIn("[output](", result.stdout)
        self.assertNotIn("**before any decision**", result.stdout)

    def test_bad_handoff_does_not_echo_path_or_contents(self):
        handoff = self.workspace / "sensitive-note.json"
        handoff.write_text('{"next_step":"secret", "next_step":"more secret"}', encoding="utf-8")
        result = self.cli("--handoff", str(handoff))
        self.assertEqual(result.returncode, 2)
        self.assertIn("repeated field", result.stderr)
        self.assertNotIn("secret", result.stderr)
        self.assertNotIn(handoff.name, result.stderr)
        handoff.write_bytes(b" " * (16 * 1024 + 1))
        result = self.cli("--handoff", str(handoff))
        self.assertEqual(result.returncode, 2)
        self.assertIn("16 KiB", result.stderr)

    def test_rejects_subfolder_and_network_path(self):
        sub = self.repo / "nested"
        sub.mkdir()
        with self.assertRaisesRegex(resume.ResumeError, "checkout root"):
            resume.snapshot(str(sub))
        with self.assertRaisesRegex(resume.ResumeError, "not a network path"):
            resume.snapshot(r"\\fixture-server\share")

    def test_unmerged_does_not_count_as_normal_change(self):
        self.git("checkout", "-qb", "other")
        (self.repo / "document.txt").write_text("other branch\n", encoding="utf-8")
        self.git("commit", "-qam", "Branch change")
        self.git("checkout", "-q", "main")
        (self.repo / "document.txt").write_text("main branch\n", encoding="utf-8")
        self.git("commit", "-qam", "Separate change")
        self.assertNotEqual(self.git("merge", "--no-ff", "other", check=False).returncode, 0)
        changes = resume.snapshot(str(self.repo))["changes"]
        self.assertEqual(changes["conflicted"], 1)
        self.assertEqual(changes["staged"], 0)
        self.assertEqual(changes["unstaged"], 0)
        self.assertFalse(changes["clean"])

    def test_git_output_is_bounded_and_counts_cannot_be_arbitrary(self):
        git = resume._trusted_git(self.repo.resolve())
        with self.assertRaisesRegex(resume.ResumeError, "too much data"):
            resume._git(git, self.repo.resolve(), ["rev-parse", "HEAD"], 1)
        self.assertEqual(self.cli("--commits", "9999").returncode, 2)


class ParserTests(unittest.TestCase):
    def test_cached_upstream_counts_do_not_expose_upstream_name(self):
        data = b"\0".join([
            b"# branch.oid " + b"a" * 40,
            b"# branch.head dev",
            b"# branch.upstream confidential-remote/dev",
            b"# branch.ab +2 -3",
        ]) + b"\0"
        result = resume._parse_status(data)
        self.assertEqual(result["upstream"], {"configured": True, "ahead": 2, "behind": 3})
        self.assertNotIn("confidential", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
