"""Test release receipts through the Project Desk CLI."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


DESK = Path(__file__).with_name("project_desk.py")
COMMIT = "a" * 40
BASELINE = "b" * 64
SETUP = b"dummy installer bytes, not executable"


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.package = self.root / "setup.txt"
        self.package.write_bytes(SETUP)
        self.digest = hashlib.sha256(SETUP).hexdigest()
        self.write("candidate", {
            "project": "Example app", "candidate_sha": COMMIT,
            "artifacts": [{"role": "setup", "path": self.package.name, "sha256": self.digest}],
        })
        self.check = {
            "id": "upgrade", "artifact": self.package.name, "kind": "manual",
            "scenario": "Upgrade and check the document hash.", "baseline_sha256": BASELINE,
        }
        self.write("checks", {"checks": [self.check]})

    def write(self, name, obj):
        (self.root / (name + ".json")).write_text(
            json.dumps({"schema_version": 1, **obj}), encoding="utf-8"
        )

    def receipt(self, *, include=False, expected=COMMIT, fmt="json"):
        args = [sys.executable, str(DESK), "receipt", str(self.root / "candidate.json"),
                "--checks", str(self.root / "checks.json"), "--expected-sha", expected,
                "--artifact-dir", str(self.root), "--format", fmt]
        if include:
            args += ["--observations", str(self.root / "observations.json")]
        return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", timeout=10)

    def read(self, code, **kwargs):
        run = self.receipt(**kwargs)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        return json.loads(run.stdout)

    def observation(self, **override):
        fingerprint = self.read(1)["checks"][0]["context_sha256"]
        row = {
            "check_id": "upgrade", "kind": "manual", "result": "pass",
            "context_sha256": fingerprint, "artifact_sha256": self.digest,
            "baseline_sha256": BASELINE, "platform": "windows-11-x64",
            "windows_build": 26200, "evidence_ref": "record-001",
        }
        row.update(override)
        self.write("observations", {"observations": [row]})
        return row

    def test_no_result_is_not_run_despite_matching_hash(self):
        result = self.read(1)
        self.assertTrue(result["artifact_hashes_match"])
        self.assertEqual(result["checks"][0]["status"], "not_run")
        self.assertFalse(result["all_required_observations_pass"])

    def test_match_never_claims_readiness(self):
        self.observation()
        result = self.read(0, include=True)
        record = result["checks"][0]
        self.assertEqual(record["status"], "passed")
        self.assertEqual(record["observation"]["evidence_ref"], "record-001")
        self.assertTrue(result["all_required_observations_pass"])
        self.assertFalse(result["release_readiness_determined"])

    def test_matching_failure_and_report(self):
        self.observation(result="fail")
        self.assertEqual(self.read(1, include=True)["checks"][0]["status"], "failed")
        run = self.receipt(include=True, fmt="markdown")
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertIn("| upgrade | manual | failed | Recorded result matches | record-001 |", run.stdout)
        self.assertIn("not independent proof", run.stdout)

    def test_skipped_is_not_run(self):
        self.write("observations", {"observations": [
            {"check_id": "upgrade", "kind": "manual", "result": "skipped"},
        ]})
        check = self.read(1, include=True)["checks"][0]
        self.assertEqual((check["status"], check["reason"]), ("not_run", "reported_skipped"))

    def test_new_check_definition_invalidates_old_result(self):
        self.observation()
        self.check["scenario"] += " Reboot and check again."
        self.write("checks", {"checks": [self.check]})
        row = self.read(1, include=True)["checks"][0]
        self.assertEqual((row["status"], row["reason"]), ("stale", "scenario_or_candidate_changed"))

    def test_insufficient_and_mismatched_observations(self):
        mismatches = [
            ({"artifact_sha256": "0" * 64}, "wrong_observed_artifact"),
            ({"baseline_sha256": "0" * 64}, "wrong_observed_baseline"),
            ({"platform": "windows-11-arm64"}, "wrong_reported_platform"),
            ({"windows_build": 19045}, "wrong_reported_platform"),
            ({"kind": "script"}, "wrong_observation_kind"),
        ]
        for overrides, reason in mismatches:
            with self.subTest(reason=reason, overrides=overrides):
                self.observation(**overrides)
                row = self.read(1, include=True)["checks"][0]
                self.assertEqual((row["status"], row["reason"]), ("stale", reason))
        row = self.observation()
        del row["baseline_sha256"]
        self.write("observations", {"observations": [row]})
        self.assertEqual(self.read(1, include=True)["checks"][0]["reason"], "wrong_observed_baseline")

    def test_replaced_and_missing_local_files(self):
        self.observation()
        self.package.write_bytes(SETUP + b"!")
        result = self.read(1, include=True)
        self.assertFalse(result["artifact_hashes_match"])
        self.assertEqual(result["checks"][0]["reason"], "artifact_hash_mismatch")
        self.package.unlink()
        self.assertEqual(self.read(1, include=True)["checks"][0]["reason"], "artifact_missing")

    def test_wrong_expected_commit(self):
        self.observation()
        result = self.read(1, include=True, expected="c" * 40)
        self.assertFalse(result["commit_matches"])
        self.assertFalse(result["artifacts"])
        self.assertEqual(result["checks"][0]["reason"], "candidate_commit_mismatch")

    def test_no_pass_when_one_of_multiple_scenarios_is_missing(self):
        self.observation()
        self.write("checks", {"checks": [self.check, {**self.check, "id": "other-check"}]})
        result = self.read(1, include=True)
        self.assertEqual([row["status"] for row in result["checks"]], ["passed", "not_run"])

    def test_rejects_duplicates_paths_unknown_results_and_oversized_inputs(self):
        row = self.observation()
        self.write("observations", {"observations": [row, row]})
        self.assertEqual(self.receipt(include=True).returncode, 2)
        self.write("observations", {"observations": [{**row, "check_id": "unknown"}]})
        self.assertEqual(self.receipt(include=True).returncode, 2)
        self.write("observations", {"observations": [{**row, "evidence_ref": "../log"}]})
        self.assertEqual(self.receipt(include=True).returncode, 2)
        self.write("checks", {"checks": [{**self.check, "artifact": "../setup.txt"}]})
        self.assertEqual(self.receipt().returncode, 2)
        (self.root / "checks.json").write_bytes(b'{"schema_version":1,"checks":[],"checks":[]}')
        self.assertEqual(self.receipt().returncode, 2)
        (self.root / "checks.json").write_bytes(b" " * (256 * 1024 + 1))
        self.assertEqual(self.receipt().returncode, 2)
        (self.root / "checks.json").write_bytes(b"[" * 10000)
        self.assertEqual(self.receipt().returncode, 2)


class ReceiptExampleTests(unittest.TestCase):
    def test_checked_in_example(self):
        examples = DESK.with_name("examples")
        args = [sys.executable, str(DESK), "receipt", str(examples / "candidate.json"),
                "--checks", str(examples / "receipt-checks.json"), "--expected-sha", COMMIT,
                "--artifact-dir", str(examples), "--observations",
                str(examples / "receipt-observations.json"), "--format", "json"]
        run = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", timeout=10)
        self.assertEqual(run.returncode, 1, run.stderr + run.stdout)
        report = json.loads(run.stdout)
        self.assertTrue(report["artifact_hashes_match"])
        self.assertEqual([r["status"] for r in report["checks"]], ["passed", "failed", "not_run"])


if __name__ == "__main__":
    unittest.main()
