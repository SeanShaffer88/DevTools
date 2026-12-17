"""Compare a staged Windows candidate with reported scenario results (read only)."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys

import windows_proof as proof

SCHEMA = 1
TARGET = "windows-11-x64"
MAX_CHECKS = 128
CHECK_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")
REFERENCE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}\Z")
SCENARIO = re.compile(r"[!-~][ -~]{0,239}\Z")
KINDS = ("manual", "script")
LIMITATION = (
    "Results are supplied observations, not independent proof of test execution, "
    "provenance, code signing, safety, or release readiness."
)


def _document(path: Path, key: str, maximum: int) -> list:
    doc = proof._read_json(path)
    if set(doc) != {"schema_version", key} or type(doc["schema_version"]) is not int or doc["schema_version"] != SCHEMA:
        raise proof.ProofInputError(f"Expected a version 1 {key} document.")
    values = doc[key]
    if not isinstance(values, list) or len(values) > maximum:
        raise proof.ProofInputError(f"Provide no more than {maximum} {key}.")
    return values


def _sha(value, description: str) -> str:
    return proof._clean_name(value, proof.HEX64, description).lower()


def _kind(value) -> str:
    if value not in KINDS:
        raise proof.ProofInputError("Check kind must be manual or script.")
    return value


def read_checks(path: Path, candidate: dict) -> list[dict]:
    entries = _document(path, "checks", MAX_CHECKS)
    if not entries:
        raise proof.ProofInputError("Declare at least one required scenario.")
    artifacts = {a["path"]: a for a in candidate["artifacts"]}
    keys = {"id", "artifact", "kind", "scenario"}
    seen = set()
    rows = []
    for raw in entries:
        if not isinstance(raw, dict) or not keys <= raw.keys() or raw.keys() - keys - {"baseline_sha256"}:
            raise proof.ProofInputError("Each check needs id, artifact, kind, scenario, and optional baseline_sha256.")
        key = proof._clean_name(raw["id"], CHECK_ID, "scenario ID")
        if key in seen:
            raise proof.ProofInputError(f"Repeated scenario ID: {key}.")
        seen.add(key)
        name = "/".join(proof._artifact_parts(raw["artifact"]))
        if name not in artifacts:
            raise proof.ProofInputError(f"Scenario {key} must reference a candidate artifact by its exact path.")
        item = artifacts[name]
        check = {
            "schema_version": SCHEMA,
            "id": key,
            "scenario": proof._clean_name(raw["scenario"], SCENARIO, "scenario instructions"),
            "kind": _kind(raw["kind"]),
            "project": candidate["project"],
            "candidate_sha": candidate["candidate_sha"],
            "artifact": name,
            "artifact_sha256": item["sha256"],
            "platform": TARGET,
            "baseline_sha256": _sha(raw["baseline_sha256"], "baseline SHA-256") if "baseline_sha256" in raw else None,
        }
        payload = json.dumps(check, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
        rows.append({**check, "context_sha256": hashlib.sha256(payload).hexdigest()})
    return rows


def read_observations(path: Path | None, keys: set[str]) -> dict[str, dict]:
    rows = {}
    if path is None:
        return rows
    skip_fields = {"check_id", "kind", "result"}
    fields = skip_fields | {"context_sha256", "artifact_sha256", "platform", "windows_build", "evidence_ref"}
    for raw in _document(path, "observations", MAX_CHECKS):
        if not isinstance(raw, dict):
            raise proof.ProofInputError("Each observation must be an object.")
        key = proof._clean_name(raw.get("check_id"), CHECK_ID, "observed scenario ID")
        if key not in keys or key in rows:
            raise proof.ProofInputError(f"Unknown or repeated scenario observation: {key}.")
        item = {"kind": _kind(raw.get("kind")), "result": raw.get("result")}
        if item["result"] == "skipped" and set(raw) == skip_fields:
            rows[key] = item
            continue
        if item["result"] not in ("pass", "fail") or not fields <= raw.keys() or raw.keys() - fields - {"baseline_sha256"}:
            raise proof.ProofInputError(f"Incomplete or invalid observation for {key}.")
        build = raw["windows_build"]
        if type(build) is not int or not 1 <= build <= 999999:
            raise proof.ProofInputError(f"Record the numeric Windows build for {key}.")
        rows[key] = {
            **item,
            "context_sha256": _sha(raw["context_sha256"], "observed scenario SHA-256"),
            "artifact_sha256": _sha(raw["artifact_sha256"], "observed artifact SHA-256"),
            "baseline_sha256": _sha(raw["baseline_sha256"], "observed baseline SHA-256") if "baseline_sha256" in raw else None,
            "platform": proof._clean_name(raw["platform"], CHECK_ID, "observed platform"),
            "windows_build": build,
            "evidence_ref": proof._clean_name(raw["evidence_ref"], REFERENCE, "evidence reference (identifier, not a path)"),
        }
    return rows


def _classify(check: dict, artifact: dict | None, observed: dict | None) -> tuple[str, str]:
    if artifact is None:
        return ("stale" if observed else "not_run"), "candidate_commit_mismatch"
    if artifact["status"] != "match":
        return ("stale" if observed else "not_run"), "artifact_" + artifact["status"]
    if observed is None:
        return "not_run", "no_observation"
    if observed["kind"] != check["kind"]:
        return "stale", "wrong_observation_kind"
    if observed["result"] == "skipped":
        return "not_run", "reported_skipped"
    if observed["artifact_sha256"] != check["artifact_sha256"]:
        return "stale", "wrong_observed_artifact"
    if observed["baseline_sha256"] != check["baseline_sha256"]:
        return "stale", "wrong_observed_baseline"
    if observed["platform"] != TARGET or observed["windows_build"] < 22000:
        return "stale", "wrong_reported_platform"
    if observed["context_sha256"] != check["context_sha256"]:
        return "stale", "scenario_or_candidate_changed"
    return ("passed" if observed["result"] == "pass" else "failed"), "matched_observation"


def report(candidate: dict, expected_sha: str, root: Path, checks: list, observed: dict) -> dict:
    expected_sha = proof._clean_name(expected_sha, proof.HEX40, "expected Git commit SHA").lower()
    commit_match = candidate["candidate_sha"] == expected_sha
    artifacts = {}
    if commit_match:
        try:
            proof._ordinary(root, stat.S_IFDIR)
        except OSError as exc:
            raise proof.ProofInputError("Artifact directory must be an existing ordinary directory.") from exc
        artifacts = {item["path"]: proof.verify_artifact(root, item) for item in candidate["artifacts"]}
    rows = []
    for check in checks:
        evidence = observed.get(check["id"])
        status, reason = _classify(check, artifacts.get(check["artifact"]), evidence)
        rows.append({**check, "status": status, "reason": reason, "observation": evidence})
    hashes_match = commit_match and all(a["status"] == "match" for a in artifacts.values())
    return {
        "schema_version": SCHEMA,
        "project": candidate["project"],
        "candidate_sha": candidate["candidate_sha"],
        "expected_sha": expected_sha,
        "commit_matches": commit_match,
        "artifact_hashes_match": hashes_match,
        "artifacts": list(artifacts.values()),
        "checks": rows,
        "all_required_observations_pass": hashes_match and all(row["status"] == "passed" for row in rows),
        "release_readiness_determined": False,
        "limitation": LIMITATION,
    }


def _markdown(result: dict) -> str:
    reason_text = {
        "candidate_commit_mismatch": "Candidate commit does not match",
        "artifact_missing": "Local file is missing",
        "artifact_unreadable": "Local file could not be checked",
        "artifact_hash_mismatch": "Local file hash does not match",
        "no_observation": "No result recorded",
        "wrong_observation_kind": "Evidence type does not match",
        "reported_skipped": "Test marked as skipped",
        "wrong_observed_artifact": "Result names different package bytes",
        "wrong_observed_baseline": "Result names different baseline bytes",
        "wrong_reported_platform": "Result is not for Windows 11 x64",
        "scenario_or_candidate_changed": "Scenario or candidate changed",
        "matched_observation": "Recorded result matches",
    }
    lines = [
        f"# Release receipt: {result['project']}",
        "",
        f"- Candidate: {result['candidate_sha']}",
        f"- Expected: {result['expected_sha']}",
        f"- Local artifact hashes: {'match' if result['artifact_hashes_match'] else 'not verified'}",
        "",
        "| Scenario | Evidence type | Status | Reason | Evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in result["checks"]:
        evidence = (row["observation"] or {}).get("evidence_ref", "")
        lines.append(
            f"| {row['id']} | {row['kind']} | {row['status'].replace('_', ' ')} | "
            f"{reason_text[row['reason']]} | {evidence} |"
        )
    return "\n".join([*lines, "", LIMITATION])


def _run(args) -> int:
    try:
        candidate = proof.read_candidate(args.candidate)
        checks = read_checks(args.checks, candidate)
        observed = read_observations(args.observations, {row["id"] for row in checks})
        result = report(candidate, args.expected_sha, args.artifact_dir, checks, observed)
    except (proof.ProofInputError, RecursionError) as exc:
        print(f"receipt: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True) if args.format == "json" else _markdown(result))
    return 0 if result["all_required_observations_pass"] else 1


def register(subparsers) -> None:
    parser = subparsers.add_parser(
        "receipt",
        help="Compare staged files with reported Windows 11 x64 test results.",
        epilog="Read only. Exit 0 applies only to the declared scenarios and supplied observations, never publication.",
    )
    parser.add_argument("candidate", type=Path, help="Windows Proof candidate manifest, version 1.")
    parser.add_argument("--checks", type=Path, required=True, help="Required scenarios for this pilot.")
    parser.add_argument("--expected-sha", required=True, help="Full Git commit SHA from an independent source.")
    parser.add_argument("--artifact-dir", type=Path, required=True, help="Directory containing staged files.")
    parser.add_argument("--observations", type=Path, help="Reported results, version 1.")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.set_defaults(handler=_run)