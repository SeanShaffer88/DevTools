import copy
import unittest

import collect_github as tool


REPO = "example-owner/example-app"
HEAD, BASE = "a" * 40, "b" * 40
PR_ID = 503
PR_PATH = f"/repos/{REPO}/pulls/5"
REF_PATH = f"/repos/{REPO}/git/ref/heads/main"
JOBS_PATH = f"/repos/{REPO}/actions/runs/700/attempts/2/jobs?per_page=100"
RUNS_PATH = f"/repos/{REPO}/actions/runs?event=pull_request&head_sha={HEAD}&per_page=100"


def fixture():
    plan = {"schema_version": 1, "projects": [{
        "repository": REPO, "pr": 5, "head": HEAD, "base": BASE,
        "required_workflows": [{"name": "CI", "jobs": ["Windows"]}],
        "manual_gates": [{"name": "Test exact Setup", "state": "pass", "evidence": "not collected"}],
    }]}
    endpoints = {
        PR_PATH: {"id": PR_ID, "number": 5, "state": "open", "draft": True, "mergeable": True,
                  "head": {"sha": HEAD}, "base": {"sha": BASE, "ref": "main",
                                                   "repo": {"full_name": REPO}}},
        REF_PATH: {"object": {"sha": BASE}},
        RUNS_PATH: {"total_count": 1, "workflow_runs": [{
            "id": 700, "run_attempt": 2, "name": "CI", "head_sha": HEAD,
            "event": "pull_request", "status": "completed", "conclusion": "success",
            "pull_requests": [{"id": PR_ID, "number": 5, "head": {"sha": HEAD},
                               "base": {"sha": BASE, "repo": {
                                   "url": f"https://api.github.com/repos/{REPO}"}}}],
        }]},
        JOBS_PATH: {"total_count": 1, "jobs": [{
            "name": "Windows", "head_sha": HEAD, "run_id": 700,
            "status": "completed", "conclusion": "success",
        }]},
    }
    return plan, endpoints


class CollectorTests(unittest.TestCase):
    def test_uses_exact_attempt_and_does_not_approve_manual_checks(self):
        plan, api = fixture()
        calls = []

        def get(path):
            calls.append(path)
            return copy.deepcopy(api[path])

        snap, incomplete = tool.collect(plan, get)
        project = snap["projects"][0]
        self.assertFalse(incomplete)
        self.assertIn(JOBS_PATH, calls)
        self.assertEqual(project["runs"][0]["base"], BASE)
        self.assertEqual(project["runs"][0]["jobs"][0]["attempt"], 2)
        self.assertEqual(project["manual_gates"], [
            {"name": "Test exact Setup", "state": "unverified"}])

    def test_job_from_stale_attempt_is_not_success(self):
        plan, api = fixture()
        api[JOBS_PATH]["jobs"][0]["run_attempt"] = 1
        snap, incomplete = tool.collect(plan, api.__getitem__)
        self.assertTrue(incomplete)
        self.assertEqual(snap["projects"][0]["runs"], [])

    def test_same_commit_run_for_another_pr_is_not_associated(self):
        plan, api = fixture()
        api[RUNS_PATH]["workflow_runs"][0]["pull_requests"][0]["id"] += 1
        del api[JOBS_PATH]
        snap, incomplete = tool.collect(plan, api.__getitem__)
        self.assertFalse(incomplete)  # the collection completed; the evidence did not pass
        run = snap["projects"][0]["runs"][0]
        self.assertIsNone(run["pr"])
        self.assertIsNone(run["base"])
        self.assertEqual(run["jobs"], [])

    def test_ref_moved_even_if_pull_metadata_did_not(self):
        plan, api = fixture()
        api[REF_PATH]["object"]["sha"] = "c" * 40
        del api[RUNS_PATH]
        snap, incomplete = tool.collect(plan, api.__getitem__)
        self.assertTrue(incomplete)
        self.assertEqual(snap["projects"][0]["runs"], [])

    def test_change_during_read_holds_the_project(self):
        plan, api = fixture()
        n = 0

        def get(path):
            nonlocal n
            value = copy.deepcopy(api[path])
            if path == RUNS_PATH:
                n += 1
                value["workflow_runs"][0]["run_attempt"] = 1 + n
            return value

        snap, incomplete = tool.collect(plan, get)
        self.assertTrue(incomplete)
        self.assertEqual(snap["projects"][0]["runs"], [])

    def test_truncated_pages_are_not_green(self):
        plan, api = fixture()
        api[RUNS_PATH]["total_count"] = 101
        _, incomplete = tool.collect(plan, api.__getitem__)
        self.assertTrue(incomplete)

    def test_invalid_paths_are_rejected_before_access(self):
        plan, _ = fixture()
        plan["projects"][0]["base_ref"] = "main/../future"
        with self.assertRaises(tool.CollectionError):
            tool.collect(plan, lambda _: self.fail("unexpected network access"))


if __name__ == "__main__":
    unittest.main()
