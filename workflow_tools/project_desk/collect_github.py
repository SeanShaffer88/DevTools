"""Collect pull-request and exact-attempt Actions evidence with GitHub GETs."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


MAX_JSON = 4 * 1024 * 1024
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}\Z", re.ASCII)
SHA = re.compile(r"[0-9a-f]{40}\Z", re.ASCII)
BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./-]{0,180}\Z", re.ASCII)
MAX_PROJECTS = 12
MAX_RUNS = 16


class CollectionError(ValueError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def parse_json(data):
    if len(data) > MAX_JSON:
        raise CollectionError("A GitHub response is too large.")

    def unique_pairs(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise CollectionError("The JSON repeats an object key.")
            out[key] = value
        return out

    try:
        value = json.loads(data, object_pairs_hook=unique_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CollectionError("A GitHub response is not valid JSON.") from exc
    if not isinstance(value, dict):
        raise CollectionError("A GitHub response has an unknown shape.")
    return value


def github_getter(gh_auth):
    opener = build_opener(NoRedirect())

    def get(path):
        if not path.startswith("/repos/") or path.startswith("//"):
            raise CollectionError("The GitHub API path is not a repository GET.")
        try:
            if gh_auth:
                proc = subprocess.run(
                    ["gh", "api", "--hostname", "github.com", "--method", "GET",
                     "-H", "X-GitHub-Api-Version: 2022-11-28", path],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20,
                    check=False,
                )
                if proc.returncode:
                    raise CollectionError("GitHub CLI could not read the requested evidence.")
                body = proc.stdout
            else:
                req = Request("https://api.github.com" + path, headers={
                    "User-Agent": "devtools-project-desk",
                    "Accept": "application/vnd.github+json",
                    "X-GitHub-Api-Version": "2022-11-28",
                })
                with opener.open(req, timeout=15) as result:
                    body = result.read(MAX_JSON + 1)
        except HTTPError as exc:
            raise CollectionError(f"GitHub GET did not succeed (HTTP {exc.code}).") from exc
        except (OSError, URLError, subprocess.TimeoutExpired) as exc:
            raise CollectionError("GitHub GET was unavailable or timed out.") from exc
        return parse_json(body)

    return get


def read_plan(path):
    with Path(path).open("rb") as f:
        return parse_json(f.read(MAX_JSON + 1))


def text_value(value, max_chars, label):
    if not isinstance(value, str) or not value.strip() or len(value) > max_chars or any(
        ord(ch) < 32 or ord(ch) == 127 for ch in value
    ):
        raise CollectionError(f"Invalid {label} in the plan.")
    return value


def positive(value):
    return type(value) is int and 0 < value <= 2**63 - 1


def observed_positive(value):
    return value if positive(value) else None


def object_or_empty(value):
    return value if isinstance(value, dict) else {}


def string_or_none(value):
    return value if isinstance(value, str) and len(value) <= 200 else None


def sanitize_plan(plan):
    if type(plan.get("schema_version")) is not int or plan["schema_version"] != 1:
        raise CollectionError("Use a plan with schema_version 1.")
    projects = plan.get("projects")
    if not isinstance(projects, list) or not 1 <= len(projects) <= MAX_PROJECTS:
        raise CollectionError(f"Supply between 1 and {MAX_PROJECTS} projects.")
    cleaned = []
    for p in projects:
        if not isinstance(p, dict):
            raise CollectionError("A plan project must be an object.")
        repo = text_value(p.get("repository"), 140, "repository")
        if not REPO.fullmatch(repo) or repo.split("/", 1)[1] in {".", ".."}:
            raise CollectionError("Use repositories in owner/name form.")
        pr = p.get("pr")
        if not positive(pr):
            raise CollectionError("Supply a positive pull request number.")
        pair = [p.get("head"), p.get("base")]
        if not all(isinstance(x, str) and SHA.fullmatch(x) for x in pair):
            raise CollectionError("Pin full lowercase Git SHAs for head and base.")
        base_ref = p.get("base_ref", "main")
        if (not isinstance(base_ref, str) or not BRANCH.fullmatch(base_ref)
                or any(not x or x in {".", ".."} for x in base_ref.split("/"))
                or ".." in base_ref):
            raise CollectionError("Use a valid base branch name.")
        workflows = p.get("required_workflows")
        if not isinstance(workflows, list) or not 1 <= len(workflows) <= 12:
            raise CollectionError("List the workflows and jobs to verify.")
        required = []
        for wf in workflows:
            if not isinstance(wf, dict):
                raise CollectionError("Each workflow must have a name and a job list.")
            name = text_value(wf.get("name"), 150, "workflow name")
            jobs = wf.get("jobs")
            if not isinstance(jobs, list) or not 1 <= len(jobs) <= 80:
                raise CollectionError("List the exact job names for each workflow.")
            names = [text_value(j, 180, "job name") for j in jobs]
            if len(names) != len(set(names)):
                raise CollectionError("Do not repeat a job name within a workflow.")
            required.append({"name": name, "jobs": names})
        if len({x["name"] for x in required}) != len(required):
            raise CollectionError("Do not repeat a workflow name in the plan.")
        manual = p.get("manual_gates", [])
        if not isinstance(manual, list) or len(manual) > 40:
            raise CollectionError("Manual gates must be a short list.")
        clean_manual = []
        for m in manual:
            if not isinstance(m, dict):
                raise CollectionError("A manual gate must be an object.")
            # GitHub collection cannot approve a manual check. Put independently
            # reviewed evidence into a separate offline snapshot instead.
            clean_manual.append({"name": text_value(m.get("name"), 180, "manual gate"),
                                 "state": "unverified"})
        label = text_value(p.get("label", repo), 120, "project label")
        item = {"label": label, "repository": repo, "pr": pr, "base_ref": base_ref,
                "head": pair[0], "base": pair[1], "required_workflows": required,
                "manual_gates": clean_manual, "runs": []}
        if "next_step" in p:
            item["next_step"] = text_value(p["next_step"], 500, "next step")
        cleaned.append(item)
    return cleaned


def list_response(response, key, limit):
    items = response.get(key)
    count = response.get("total_count")
    if (not isinstance(items, list) or type(count) is not int or count < 0
            or count != len(items) or len(items) > limit
            or not all(isinstance(x, dict) for x in items)):
        raise CollectionError("GitHub evidence is incomplete or has too many entries.")
    return items


def association(run, repo, number, pull_id):
    links = run.get("pull_requests")
    if not isinstance(links, list):
        return None
    pairs = [x for x in links if isinstance(x, dict) and x.get("number") == number]
    if len(pairs) != 1:
        return None
    observed = pairs[0]
    base = object_or_empty(observed.get("base"))
    base_repo = object_or_empty(base.get("repo"))
    if (base_repo.get("full_name") != repo
            and base_repo.get("url") != f"https://api.github.com/repos/{repo}"):
        return None
    if observed.get("id") != pull_id:
        return None
    return observed


def belongs(pr, project):
    h, b = (object_or_empty(pr.get(k)) for k in ("head", "base"))
    return (pr.get("number") == project["pr"] and pr.get("state") == "open"
            and object_or_empty(b.get("repo")).get("full_name") == project["repository"]
            and h.get("sha") == project["head"] and b.get("sha") == project["base"]
            and b.get("ref") == project["base_ref"])


def run_identity(run):
    return (observed_positive(run.get("id")), observed_positive(run.get("run_attempt")),
            string_or_none(run.get("head_sha")), string_or_none(run.get("event")))


def collect_project(get, project):
    repo, pr, head = (project[k] for k in ("repository", "pr", "head"))
    prefix = f"/repos/{repo}"
    pr_path = f"{prefix}/pulls/{pr}"
    req = {w["name"] for w in project["required_workflows"]}
    ref_path = f"{prefix}/git/ref/heads/{quote(project['base_ref'], safe='/')}"

    def exact_live_base():
        return object_or_empty(get(ref_path).get("object")).get("sha") == project["base"]

    current = get(pr_path)
    pull_id = current.get("id")
    if current.get("state") != "open":
        raise CollectionError("The live pull request is not open.")
    if not belongs(current, project) or not positive(pull_id):
        raise CollectionError("The live pull request does not match the pinned commits.")
    if not exact_live_base():
        raise CollectionError("The live base branch has moved beyond the pinned commit.")
    project["draft"] = current.get("draft") is True
    if current.get("mergeable") is not True:
        project["manual_gates"].append(
            {"name": "Resolve or verify the merge state", "state": "unverified"})
    query = urlencode({"event": "pull_request", "head_sha": head, "per_page": 100})
    runs_path = f"{prefix}/actions/runs?{query}"

    def matching_runs():
        all_runs = list_response(get(runs_path), "workflow_runs", 100)
        selected = [w for w in all_runs if isinstance(w.get("name"), str) and w["name"] in req]
        if len(selected) > MAX_RUNS:
            raise CollectionError("Too many workflow runs for a bounded check.")
        return selected

    first = matching_runs()
    entries = []
    for run in first:
        run_id, attempt, run_head, event = run_identity(run)
        if run_id is None or attempt is None:
            raise CollectionError("An Actions run has no exact run or attempt identifier.")
        link = association(run, repo, pr, pull_id)
        # The list endpoint can return a run on an identical commit for
        # another PR. Keep it as ambiguous evidence rather than assuming it
        # passed for this PR. A future exact check can resolve it.
        observed = None
        if link and object_or_empty(link.get("head")).get("sha") == run_head:
            observed = object_or_empty(link.get("base")).get("sha")
        status = string_or_none(run.get("status"))
        conclusion = string_or_none(run.get("conclusion"))
        jobs = []
        if (run_head == head and event == "pull_request" and observed == project["base"]
                and status == "completed"):
            jobs_endpoint = f"{prefix}/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100"
            for job in list_response(get(jobs_endpoint), "jobs", 100):
                if (job.get("run_id") != run_id or job.get("head_sha") != head
                        or job.get("run_attempt", attempt) != attempt):
                    raise CollectionError("A posted job does not match the exact workflow attempt.")
                name = string_or_none(job.get("name"))
                if name is None:
                    raise CollectionError("A posted Actions job has no usable name.")
                jobs.append({"name": name, "attempt": attempt,
                             "status": string_or_none(job.get("status")),
                             "conclusion": string_or_none(job.get("conclusion"))})
        entries.append({"workflow": run["name"], "id": run_id, "attempt": attempt,
                        "head": run_head, "base": string_or_none(observed),
                        "pr": pr if observed else None, "event": event,
                        "status": status, "conclusion": conclusion, "jobs": jobs})
    if (not belongs(get(pr_path), project) or not exact_live_base() or
            [run_identity(r) for r in first] != [run_identity(r) for r in matching_runs()]):
        raise CollectionError("The refs or run attempts changed during collection. Check again.")
    return entries


def collect(plan, get):
    projects = sanitize_plan(plan)
    incomplete = False
    for project in projects:
        try:
            project["runs"] = collect_project(get, project)
        except CollectionError as exc:
            incomplete = True
            project["manual_gates"].append(
                {"name": "Collect exact GitHub evidence", "state": "unverified"})
            prior = project.get("next_step", "")
            project["next_step"] = (str(exc) + " " + prior).strip()
    return {"schema_version": 1,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "projects": projects}, incomplete


def handler(args):
    try:
        snapshot, incomplete = collect(read_plan(args.plan), github_getter(args.gh_auth))
        print(json.dumps(snapshot, ensure_ascii=True, indent=2))
    except (OSError, CollectionError) as exc:
        print(f"Cannot read the release plan: {exc}", file=sys.stderr)
        return 2
    # Collection success is not a finding of release readiness.
    return 1 if incomplete else 0


def register(subparsers):
    cmd = subparsers.add_parser("github-snapshot", help="Collect read-only GitHub evidence")
    cmd.add_argument("plan", type=Path, help="JSON file with exact candidate and required jobs")
    cmd.add_argument("--gh-auth", action="store_true",
                     help="Explicitly use the existing GitHub CLI login for GitHub GETs")
    cmd.set_defaults(handler=handler)
