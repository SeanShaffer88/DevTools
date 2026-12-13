"""Evidence classification and command-line tests for Release Desk."""

import argparse
import contextlib
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from release_desk import EvidenceError, evaluate, markdown, register


HEAD = "c" * 40
BASE = "b" * 40
OLD = "d" * 40
DIGEST = "a" * 64


def fixture():
    run = {"workflow": "CI", "id": 205, "attempt": 1, "head": HEAD,
           "base": BASE, "pr": 107, "event": "pull_request",
           "status": "completed", "conclusion": "success",
           "jobs": [{"name": "Windows", "attempt": 1, "run_id": 205,
                     "status": "completed", "conclusion": "success"}]}
    gate = {"name": "VM upgrade", "state": "passed", "head": HEAD, "base": BASE,
            "expected_artifact_sha256": DIGEST, "artifact_sha256": DIGEST,
            "evidence": "Verified upgrade with the exact synthetic installer."}
    return {"schema_version": 1, "checked_at": "2026-12-13T22:00Z", "projects": [
        {"label": "Test app", "repository": "example-org/app", "pr": 107,
         "head": HEAD, "base": BASE, "required_workflows": [{"name": "CI", "jobs": ["Windows"]}],
         "runs": [run], "manual_gates": [gate], "next_step": "Keep the VM evidence."}]}


class ClassificationTests(unittest.TestCase):
    def check(self, evidence):
        return evaluate(evidence)["projects"][0]

    def test_exact_workflow_job_and_manual_proof_pass(self):
        evidence = fixture()
        report = evaluate(evidence)
        self.assertEqual(report["status"], "passed")
        self.assertIn("Not a release authorization", report["scope"])
        self.assertEqual(report["checked_at"], "2026-12-13T22:00Z")
        self.assertEqual(self.check(evidence)["manual_gates"][0]["status"], "passed")

    def test_the_newest_attempt_is_not_replaced_by_an_old_pass(self):
        evidence = fixture()
        project = evidence["projects"][0]
        retry = dict(project["runs"][0], attempt=2, status="in_progress", conclusion=None)
        project["runs"].insert(0, retry)
        check = self.check(evidence)["workflows"][0]
        self.assertEqual((check["status"], check["attempt"]), ("pending", 2))

    def test_a_new_run_with_unknown_base_does_not_use_an_old_pass(self):
        evidence = fixture()
        project = evidence["projects"][0]
        rerun = dict(project["runs"][0], id=210, attempt=1)
        del rerun["base"]
        project["runs"].append(rerun)
        check = self.check(evidence)["workflows"][0]
        self.assertEqual((check["status"], check["run_id"]), ("unverified", 210))
        self.assertIn("base", check["detail"])

    def test_wrong_event_pr_head_or_base_never_passes(self):
        for attribute, value in (("event", "push"), ("pr", 108), ("head", OLD), ("base", OLD)):
            with self.subTest(attribute=attribute):
                evidence = fixture()
                evidence["projects"][0]["runs"][0][attribute] = value
                self.assertEqual(self.check(evidence)["status"], "unverified")

    def test_conflicting_records_for_one_run_are_unknown(self):
        evidence = fixture()
        runs = evidence["projects"][0]["runs"]
        runs.append(dict(runs[0], conclusion="failure"))
        self.assertEqual(self.check(evidence)["workflows"][0]["status"], "unverified")

    def test_unknown_run_attempt_invalidates_newest_selection(self):
        evidence = fixture()
        runs = evidence["projects"][0]["runs"]
        runs.append(dict(runs[0], id=206, attempt=None))
        self.assertEqual(self.check(evidence)["status"], "unverified")

    def test_aggregate_success_does_not_cover_a_missing_job(self):
        evidence = fixture()
        evidence["projects"][0]["runs"][0]["jobs"] = []
        wf = self.check(evidence)["workflows"][0]
        self.assertEqual((wf["status"], wf["jobs"][0]["status"]), ("unverified", "unverified"))

    def test_job_id_and_attempt_must_match_the_workflow(self):
        for key, value in (("attempt", 2), ("attempt", None), ("run_id", 999)):
            with self.subTest(key=key, value=value):
                evidence = fixture()
                evidence["projects"][0]["runs"][0]["jobs"][0][key] = value
                self.assertEqual(self.check(evidence)["status"], "unverified")

    def test_failed_skipped_or_neutral_jobs_are_not_green(self):
        for value in ("failure", "skipped", "neutral", "cancelled", "timed_out"):
            with self.subTest(value=value):
                evidence = fixture()
                evidence["projects"][0]["runs"][0]["jobs"][0]["conclusion"] = value
                self.assertEqual(self.check(evidence)["status"], "blocked")

    def test_manual_status_only_is_not_evidence(self):
        evidence = fixture()
        gate = evidence["projects"][0]["manual_gates"][0]
        del gate["evidence"]
        check = self.check(evidence)["manual_gates"][0]
        self.assertEqual(check["status"], "unverified")
        self.assertIn("reference", check["detail"])

    def test_wrong_manual_source_or_artifact_is_not_evidence(self):
        for key, value in (("artifact_sha256", "e" * 64), ("head", OLD), ("base", OLD)):
            with self.subTest(key=key):
                evidence = fixture()
                evidence["projects"][0]["manual_gates"][0][key] = value
                self.assertEqual(self.check(evidence)["status"], "unverified")

    def test_manual_unverified_is_supported_and_non_green(self):
        evidence = fixture()
        evidence["projects"][0]["manual_gates"] = [{"name": "Windows", "state": "unverified"}]
        self.assertEqual(self.check(evidence)["status"], "unverified")

    def test_job_and_workflow_require_at_least_one_configured_gate(self):
        evidence = fixture()
        evidence["projects"][0]["required_workflows"][0]["jobs"] = []
        with self.assertRaisesRegex(EvidenceError, "at least one"):
            evaluate(evidence)
        evidence["projects"][0]["required_workflows"] = []
        with self.assertRaisesRegex(EvidenceError, "at least one"):
            evaluate(evidence)

    def test_short_shas_boolean_numbers_and_path_like_repo_are_invalid(self):
        for key, value in (("head", "abc123"), ("pr", True), ("repository", "org/..")):
            with self.subTest(key=key, value=value):
                evidence = fixture()
                evidence["projects"][0][key] = value
                with self.assertRaises(EvidenceError):
                    evaluate(evidence)

    def test_untrusted_display_text_cannot_make_explicit_markdown(self):
        evidence = fixture()
        project = evidence["projects"][0]
        project["label"] = "<script>\n### Spoof"
        project["next_step"] = "[link](https://untrusted.example)"
        out = markdown(evaluate(evidence))
        self.assertIn("&lt;script&gt;", out)
        self.assertNotIn("\n### Spoof", out)
        self.assertNotIn("[link](https:", out)
        self.assertIn("https://github.com/example-org/app/pull/107", out)
        self.assertIn("/actions/runs/205/attempts/1", out)


class EntryPointTests(unittest.TestCase):
    def invoke(self, path, format):
        tool = Path(__file__).resolve().with_name("release_desk.py")
        return subprocess.run([sys.executable, "-B", str(tool), str(path), "--format", format],
                              capture_output=True, text=True, timeout=10)

    def test_integrated_register_produces_a_json_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "snapshot.json")
            path.write_text(json.dumps(fixture()), encoding="utf-8")
            parser = argparse.ArgumentParser()
            register(parser.add_subparsers(required=True))
            args = parser.parse_args(["release", str(path), "--format", "json"])
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(args.handler(args), 0)
            self.assertEqual(json.loads(stdout.getvalue())["status"], "passed")

    def test_standalone_cli_keeps_report_and_exit_status_on_non_green(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "snapshot.json")
            data = copy.deepcopy(fixture())
            data["projects"][0]["runs"][0]["conclusion"] = "failure"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = self.invoke(path, "markdown")
            self.assertEqual(result.returncode, 1)
            self.assertIn("Conclusion: failure", result.stdout)
            self.assertEqual(result.stderr, "")

    def test_invalid_or_duplicate_json_fails_without_a_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "snapshot.json")
            for source in ("not json", '{"schema_version":2,"schema_version":1,"projects":[]}'):
                with self.subTest(source=source):
                    path.write_text(source, encoding="utf-8")
                    result = self.invoke(path, "json")
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("Release Desk:", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
