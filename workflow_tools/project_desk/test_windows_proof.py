"""Tests for local-artifact Windows proof reports."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import windows_proof as proof

SHA = "a" * 40
DATA = b"synthetic artifact bytes, never executed"
DIGEST = hashlib.sha256(DATA).hexdigest()
SCRIPT = Path(proof.__file__).resolve()


class WindowsProofTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.artifacts = self.root / "staging"
        self.artifacts.mkdir()
        (self.artifacts / "Setup.exe").write_bytes(DATA)
        (self.artifacts / "Portable.paf.exe").write_bytes(DATA)
        self.input = self.root / "candidate.json"
        self.data = {
            "schema_version": 1, "project": "Sample project", "candidate_sha": SHA,
            "baseline_versions": ["v1.13.0", "v1.12.0"],
            "artifacts": [
                {"role": "setup", "path": "Setup.exe", "sha256": DIGEST},
                {"role": "portable", "path": "Portable.paf.exe", "sha256": DIGEST},
            ],
        }
        self._json(self.input, self.data)

    @staticmethod
    def _json(path, obj):
        path.write_text(json.dumps(obj), encoding="utf-8")
        return path

    def _invoke(self, *args, sha=SHA, folder=None):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "proof", str(self.input), "--expected-sha",
             sha, "--artifact-dir", str(folder or self.artifacts), "--format", "json", *map(str, args)],
            cwd=self.root, capture_output=True, text=True, timeout=6,
        )

    def _receipt(self, candidate=None, *, status="PASS", system="Windows"):
        candidate = candidate or proof.read_candidate(self.input)
        return {
            "tool": "fieldverify", "machine": {"system": system, "hostname": "TEST-PRIVATE-HOST"},
            "results": [
                {"id": item["id"], "kind": "manual", "status": status,
                 "detail": "TEST-PRIVATE-RESULT"}
                for item in proof.make_checklist(candidate)["checks"]
            ],
        }

    def test_windows_path_and_handle_use_stable_identity(self):
        from types import SimpleNamespace
        common = dict(st_dev=5, st_ino=6, st_size=40, st_mtime_ns=7)
        path = SimpleNamespace(**common, st_mode=0o100777, st_ctime_ns=8)
        handle = SimpleNamespace(**common, st_mode=0o100666, st_ctime_ns=9)
        self.assertTrue(proof._same_file_across_stat_sources(path, handle, windows=True))
        self.assertFalse(proof._same_file_across_stat_sources(path, handle, windows=False))
        handle.st_ino += 1
        self.assertFalse(proof._same_file_across_stat_sources(path, handle, windows=True))
        path.st_ino = handle.st_ino = 0
        self.assertFalse(proof._same_file_across_stat_sources(path, handle, windows=True))

    def test_actual_cli_writes_only_manual_checklist(self):
        checklist = self.root / "checklist.json"
        run = self._invoke("--checklist-out", checklist)
        self.assertEqual(run.returncode, 0, run.stderr)
        output = json.loads(run.stdout)
        self.assertTrue(output["artifact_hashes_match"])
        self.assertFalse(output["native_windows_verified"])
        self.assertFalse(output["release_readiness_determined"])
        self.assertTrue(all(a["actual_sha256"] == DIGEST for a in output["artifacts"]))
        self.assertTrue(all(row["status"] == "NOT_RECORDED" for row in output["manual_checks"]))
        plan = json.loads(checklist.read_text(encoding="utf-8"))
        self.assertEqual(plan["project_desk"]["candidate_sha"], SHA)
        self.assertEqual(plan["project_desk"]["manifest_sha256"], output["manifest_sha256"])
        self.assertTrue(all(check["kind"] == "manual" and "argv" not in check for check in plan["checks"]))
        titles = " ".join(check["title"] for check in plan["checks"])
        for required in ("Clean install", "v1.13.0", "v1.12.0", "Windows uninstall", "Portable launch"):
            self.assertIn(required, titles)

    def test_wrong_commit_halts_before_reading_artifacts(self):
        run = self._invoke(sha="b" * 40, folder=self.root / "absent")
        self.assertEqual(run.returncode, 1, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["identity"], "commit_mismatch")
        self.assertEqual(result["artifacts"], [])

    def test_hash_mismatch_does_not_emit_a_checklist(self):
        (self.artifacts / "Setup.exe").write_bytes(DATA + b"changed")
        path = self.root / "never-created"
        run = self._invoke("--checklist-out", path)
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertFalse(path.exists())
        result = json.loads(run.stdout)
        self.assertFalse(result["artifact_hashes_match"])
        self.assertIn("hash_mismatch", {x["status"] for x in result["artifacts"]})

    def test_manifest_refuses_parent_absolute_ads_and_windows_devices(self):
        for path in ("../escape.exe", "/absolute.exe", "x:stream", "some\\artifact.exe",
                     "NUL.exe", "unc//package.exe", "directory. /x.exe"):
            with self.subTest(path=path):
                data = copy.deepcopy(self.data)
                data["artifacts"][0]["path"] = path
                self._json(self.input, data)
                with self.assertRaises(proof.ProofInputError):
                    proof.read_candidate(self.input)

    def test_linked_artifact_that_matches_hash_is_never_accepted(self):
        external = self.root / "external.exe"
        external.write_bytes(DATA)
        local = self.artifacts / "Setup.exe"
        local.unlink()
        try:
            local.symlink_to(external)
        except OSError:
            self.skipTest("symlink creation is not available")
        result, _, status = proof.report(proof.read_candidate(self.input), SHA, self.artifacts)
        self.assertEqual(status, 1)
        self.assertEqual(next(a["status"] for a in result["artifacts"] if a["role"] == "setup"), "unreadable")

    def test_file_named_result_cannot_overwrite_anything(self):
        existing = self.root / "checklist.json"
        existing.write_text("existing", encoding="utf-8")
        run = self._invoke("--checklist-out", existing)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(existing.read_text(encoding="utf-8"), "existing")

    def test_field_results_are_attributed_but_never_certify_native_proof(self):
        receipt = self._json(self.root / "results.json", self._receipt())
        run = self._invoke("--field-results", receipt)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["field_report_scope"], "reported_windows")
        self.assertTrue(all(row["status"] == "PASS" for row in result["manual_checks"]))
        self.assertTrue(all(row["evidence"] == "operator_attestation_only" for row in result["manual_checks"]))
        self.assertFalse(result["native_windows_verified"])
        self.assertFalse(result["release_readiness_determined"])
        self.assertNotIn("TEST-PRIVATE", run.stdout)

    def test_field_skips_and_wrong_reported_platform_are_not_native_proof(self):
        receipt = self._json(self.root / "results.json", self._receipt(status="SKIPPED-MANUAL", system="Linux"))
        run = self._invoke("--field-results", receipt)
        self.assertEqual(run.returncode, 1, run.stderr)
        result = json.loads(run.stdout)
        self.assertTrue(all(row["status"] == "SKIPPED-MANUAL" for row in result["manual_checks"]))
        self.assertFalse(result["native_windows_verified"])

    def test_receipt_from_different_baseline_is_rejected(self):
        receipt = self._json(self.root / "results.json", self._receipt())
        self.data["baseline_versions"] = ["v1.99.0"]
        self._json(self.input, self.data)
        run = self._invoke("--field-results", receipt)
        self.assertEqual(run.returncode, 2)
        self.assertIn("receipt", run.stderr.lower())

    def test_failed_operator_check_is_not_green(self):
        receipt = self._receipt()
        receipt["results"][0]["status"] = "FAIL"
        run = self._invoke("--field-results", self._json(self.root / "results.json", receipt))
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertFalse(json.loads(run.stdout)["native_windows_verified"])

    def test_duplicate_file_paths_rejected_case_insensitively(self):
        self.data["artifacts"][1]["path"] = "SETUP.exe"
        self._json(self.input, self.data)
        with self.assertRaises(proof.ProofInputError):
            proof.read_candidate(self.input)


if __name__ == "__main__":
    unittest.main()
