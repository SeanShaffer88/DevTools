"""Evaluate a read-only release evidence snapshot, not a release authorization.

Input schema v1:
  {"schema_version": 1, "checked_at": "optional timestamp", "projects": [...]}
Each project has label, repository (owner/name), pr, full head and base Git
SHAs, and required_workflows (unique {"name": ..., "jobs": [exact names]}).
Its runs contain workflow, id, attempt, observed head/base/pr/event/status/
conclusion, and jobs (name, observed attempt/status/conclusion, optional run_id).
A project may provide next_step and manual_gates [{name, state, ...}]. A passed
manual gate needs an evidence reference and matching observed head/base. If it
requires an exact artifact, supply expected_artifact_sha256 and include the
observed artifact_sha256 from the evidence.

Missing observed values must stay missing. The newest recorded run for each
required workflow is used (highest run ID, then attempt); an older successful
run must never conceal missing or non-green current evidence. Run IDs identify
ordered observations from one GitHub repository. This command does not verify
the source of a snapshot, contact GitHub, or make a release decision.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from collections import Counter


MAX_BYTES = 2 * 1024 * 1024
SHA = re.compile(r"(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})\Z")
SHA256 = re.compile(r"[a-fA-F0-9]{64}\Z")
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,99}/[A-Za-z0-9_.-]{1,100}\Z")
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]+")
PENDING = {"queued", "in_progress", "pending", "requested", "waiting"}
PR_EVENT = "pull_request"
OUTCOME_ORDER = ("blocked", "unverified", "pending", "passed")


class EvidenceError(ValueError):
    """The evidence file does not match the required input structure."""


def object_at(value, where):
    if not isinstance(value, dict):
        raise EvidenceError(f"{where} must be an object")
    return value


def array_at(value, where, limit):
    if not isinstance(value, list) or len(value) > limit:
        raise EvidenceError(f"{where} must be an array of at most {limit} items")
    return value


def plain(value, limit=200):
    if not isinstance(value, str):
        return ""
    value = CONTROL.sub(" ", value).strip()
    return value if len(value) <= limit else value[: limit - 1] + "…"


def need_text(value, where, limit=160):
    if not isinstance(value, str) or len(value) > limit or not plain(value, limit):
        raise EvidenceError(f"{where} must be non-empty text of at most {limit} characters")
    return plain(value, limit)


def positive(value):
    # Booleans are not GitHub IDs or attempt numbers.
    return type(value) is int and 0 < value <= 9_223_372_036_854_775_807


def exact_hex(observed, expected, pattern=SHA):
    return (
        isinstance(observed, str)
        and pattern.fullmatch(observed) is not None
        and observed.lower() == expected.lower()
    )


def unique(items, where):
    if len(set(items)) != len(items):
        raise EvidenceError(f"{where} contains duplicate names")


def combine(statuses):
    counts = Counter(statuses)
    return next((status for status in OUTCOME_ORDER if counts[status]), "unverified")


def result(name, status, detail, **extra):
    return {"name": name, "status": status, "detail": detail, **extra}


def check_state(status, conclusion):
    if isinstance(status, str) and status in PENDING:
        return "pending", f"Status: {plain(status, 50)}."
    if status != "completed":
        return "unverified", "No supported completion status was recorded."
    if conclusion == "success":
        return "passed", "Completed successfully."
    if not plain(conclusion, 50):
        return "unverified", "The completed check has no recorded conclusion."
    return "blocked", f"Conclusion: {plain(conclusion, 50)}."


def check_job(job_name, jobs, run):
    found = [job for job in jobs if job.get("name") == job_name]
    if len(found) != 1:
        why = "Required job missing." if not found else "More than one job has this name."
        return result(job_name, "unverified", why)
    job = found[0]
    if not positive(job.get("attempt")) or job["attempt"] != run["attempt"]:
        return result(job_name, "unverified", "Job attempt does not match the workflow attempt.")
    if "run_id" in job and (not positive(job["run_id"]) or job["run_id"] != run["id"]):
        return result(job_name, "unverified", "Job run ID does not match the workflow run.")
    status, why = check_state(job.get("status"), job.get("conclusion"))
    return result(job_name, status, why)


def check_workflow(name, required_jobs, runs, candidate):
    found = [run for run in runs if run.get("workflow") == name]
    if not found:
        return result(name, "unverified", "No matching workflow run was recorded.")
    if any(not positive(run.get("id")) or not positive(run.get("attempt")) for run in found):
        return result(name, "unverified", "A run is missing its ID or attempt; newest evidence is unknown.")
    newest = max((run["id"], run["attempt"]) for run in found)
    matches = [run for run in found if (run["id"], run["attempt"]) == newest]
    if any(run != matches[0] for run in matches[1:]):
        return result(name, "unverified", "Recorded evidence disagrees for the newest run attempt.",
                      run_id=newest[0], attempt=newest[1])
    run = matches[0]
    reference = {"run_id": run["id"], "attempt": run["attempt"]}
    mismatch = []
    if not exact_hex(run.get("head"), candidate["head"]):
        mismatch.append("head")
    if not exact_hex(run.get("base"), candidate["base"]):
        mismatch.append("base")
    if not positive(run.get("pr")) or run["pr"] != candidate["pr"]:
        mismatch.append("PR")
    if run.get("event") != PR_EVENT:
        mismatch.append("pull_request event")
    if mismatch:
        return result(name, "unverified", f"Newest run does not verify: {', '.join(mismatch)}.", **reference)
    status, why = check_state(run.get("status"), run.get("conclusion"))
    if status != "passed":
        return result(name, status, why, **reference)
    jobs = [
        object_at(job, "recorded job")
        for job in array_at(run.get("jobs", []), "recorded jobs", 500)
    ]
    findings = [check_job(required, jobs, run) for required in required_jobs]
    status = combine([finding["status"] for finding in findings])
    why = "All required jobs passed." if status == "passed" else "One or more required jobs are not green."
    return result(name, status, why, jobs=findings, **reference)


def check_manual(gate, candidate):
    name = need_text(gate.get("name"), "manual gate name")
    state = gate.get("state")
    if state in ("failed", "blocked", "skipped", "cancelled"):
        why = plain(gate.get("note")) or f"State: {state}."
        return result(name, "blocked", why)
    if state == "pending":
        return result(name, "pending", plain(gate.get("note")) or "Manual proof is pending.")
    if state not in ("passed", "pass", "success"):
        return result(name, "unverified", plain(gate.get("note")) or "Manual proof has not been verified.")
    evidence = plain(gate.get("evidence"), 300)
    expected_artifact = gate.get("expected_artifact_sha256")
    if expected_artifact is not None and (
        not isinstance(expected_artifact, str) or not SHA256.fullmatch(expected_artifact)
    ):
        raise EvidenceError("expected_artifact_sha256 must be a 64-character hexadecimal SHA-256")
    if not evidence:
        return result(name, "unverified", "No evidence reference was recorded for the reported pass.")
    if not exact_hex(gate.get("head"), candidate["head"]) or not exact_hex(gate.get("base"), candidate["base"]):
        return result(name, "unverified", "Manual proof source does not match this head and base.")
    if expected_artifact and not exact_hex(gate.get("artifact_sha256"), expected_artifact, SHA256):
        return result(name, "unverified", "Manual proof does not match the expected artifact SHA-256.")
    return result(name, "passed", "Manual proof recorded for the exact candidate.", evidence=evidence)


def check_project(raw):
    project = object_at(raw, "project")
    label = need_text(project.get("label"), "project label")
    repository = project.get("repository")
    if not isinstance(repository, str) or not REPOSITORY.fullmatch(repository) or repository.endswith(("/.", "/..")):
        raise EvidenceError("repository must have the form owner/name")
    if not positive(project.get("pr")):
        raise EvidenceError("project PR must be a positive integer")
    for side in ("head", "base"):
        if not isinstance(project.get(side), str) or not SHA.fullmatch(project[side]):
            raise EvidenceError(f"project {side} must be a full Git SHA")
    candidate = {"label": label, "repository": repository, "pr": project["pr"],
                 "head": project["head"], "base": project["base"]}
    raw_required = array_at(project.get("required_workflows"), "required workflows", 100)
    if not raw_required:
        raise EvidenceError("each candidate must declare at least one required workflow")
    required = []
    for raw_workflow in raw_required:
        workflow = object_at(raw_workflow, "required workflow")
        name = need_text(workflow.get("name"), "workflow name")
        jobs = [
            need_text(job, "required job name")
            for job in array_at(workflow.get("jobs"), "required jobs", 100)
        ]
        if not jobs:
            raise EvidenceError(f"{name} must declare at least one required job")
        unique(jobs, "required jobs")
        required.append((name, jobs))
    unique([name for name, _ in required], "required workflows")
    runs = [object_at(run, "recorded run") for run in array_at(project.get("runs", []), "runs", 500)]
    gates = [
        object_at(gate, "manual gate")
        for gate in array_at(project.get("manual_gates", []), "manual gates", 100)
    ]
    checked = [check_workflow(name, jobs, runs, candidate) for name, jobs in required]
    manual = [check_manual(gate, candidate) for gate in gates]
    unique([gate["name"] for gate in manual], "manual gates")
    status = combine([check["status"] for check in checked + manual])
    candidate.update(status=status, workflows=checked, manual_gates=manual)
    if isinstance(project.get("draft"), bool):
        candidate["draft"] = project["draft"]
    if plain(project.get("next_step"), 400):
        candidate["next_step"] = plain(project["next_step"], 400)
    return candidate


def evaluate(snapshot):
    source = object_at(snapshot, "evidence snapshot")
    if type(source.get("schema_version")) is not int or source["schema_version"] != 1:
        raise EvidenceError("evidence snapshot must use schema_version 1")
    entries = array_at(source.get("projects"), "projects", 100)
    if not entries:
        raise EvidenceError("projects must include at least one candidate")
    projects = [check_project(entry) for entry in entries]
    report = {"schema_version": 1, "status": combine([project["status"] for project in projects]),
              "projects": projects, "scope": "Recorded checks only. Not a release authorization."}
    if plain(source.get("checked_at"), 80):
        report["checked_at"] = plain(source["checked_at"], 80)
    return report


def md(value):
    # Report content is text. Escape raw Markdown punctuation and HTML so a
    # note, name, or status cannot introduce explicit Markdown markup.
    value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\\x60*_\[\]#|!~])", r"\\\1", value)


def markdown(report):
    lines = ["# Release Desk", "", report["scope"]]
    if report.get("checked_at"):
        lines.append(f"Snapshot: {md(report['checked_at'])}.")
    for project in report["projects"]:
        repo, pr = project["repository"], project["pr"]
        url = f"https://github.com/{repo}/pull/{pr}"
        draft = " · draft" if project.get("draft") else ""
        status = project["status"].capitalize()
        lines += ["", f"## {md(project['label'])} · {status}",
                  f"[{md(repo)} #{pr}]({url}){draft} · head {project['head'][:10]} · base {project['base'][:10]}",
                  ""]
        for check in project["workflows"]:
            detail = md(check["detail"])
            ref = ""
            if "run_id" in check:
                run_id, attempt = check["run_id"], check["attempt"]
                ref = f" · [run {run_id}, attempt {attempt}](https://github.com/{repo}/actions/runs/{run_id}/attempts/{attempt})"
            lines.append(f"- {check['status'].capitalize()}: {md(check['name'])}{ref}. {detail}".rstrip())
            for job in check.get("jobs", []):
                if job["status"] != "passed":
                    lines.append(f"  - {job['status'].capitalize()}: {md(job['name'])}. {md(job['detail'])}")
        for gate in project["manual_gates"]:
            evidence = f" Reference: {md(gate['evidence'])}" if gate.get("evidence") else ""
            lines.append(f"- {gate['status'].capitalize()} (manual): {md(gate['name'])}. {md(gate['detail'])}{evidence}")
        if project.get("next_step"):
            lines += ["", f"Next: {md(project['next_step'])}"]
    return "\n".join(lines)


def read_snapshot(path):
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise EvidenceError("evidence snapshot must be at most 2 MiB")
    def checked_object(pairs):
        output = {}
        for key, value in pairs:
            if key in output:
                raise EvidenceError("evidence snapshot has a duplicate JSON field")
            output[key] = value
        return output

    def invalid_number(_):
        raise EvidenceError("evidence snapshot has a non-finite JSON number")

    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=checked_object,
                      parse_constant=invalid_number)


def command(args):
    try:
        report = evaluate(read_snapshot(args.snapshot))
    except OSError as exc:
        print(f"Release Desk: cannot read the evidence snapshot ({exc.strerror or 'I/O error'}).", file=sys.stderr)
        return 2
    except (EvidenceError, UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        print(f"Release Desk: {plain(str(exc), 240)}.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.format == "json" else markdown(report))
    return 0 if report["status"] == "passed" else 1


def register(subparsers):
    parser = subparsers.add_parser("release", help="Review local release evidence without publishing")
    parser.add_argument("snapshot", type=Path, help="Path to a Release Desk evidence snapshot")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.set_defaults(handler=command)
    return parser


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subparsers = parser.add_subparsers(required=True)
    register(subparsers)
    args = parser.parse_args(["release", *(sys.argv[1:] if argv is None else argv)])
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
