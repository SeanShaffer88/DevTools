"""Read-only release artifact checks and manual FieldVerify checklist generation."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from contextlib import ExitStack

SCHEMA = 1
MAX_JSON_BYTES = 256 * 1024
MAX_ARTIFACT_BYTES = 8 * 1024**3
MAX_ARTIFACTS = 32
HEX40 = re.compile(r"[0-9a-fA-F]{40}\Z")
HEX64 = re.compile(r"[0-9a-fA-F]{64}\Z")
LABEL = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9 ._+-]{0,79}\Z")
SEGMENT = re.compile(r"[a-zA-Z0-9._+() -]{1,128}\Z")
WINDOWS_RESERVED = re.compile(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|\Z)", re.I)
ROLES = {"setup", "portable", "other"}
MANUAL_STATUSES = {"PASS", "FAIL", "SKIPPED-MANUAL"}


class ProofInputError(ValueError):
    """Invalid manifest, incompatible receipt, or output error."""


def _duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ProofInputError(f"Duplicate JSON property: {key!r}")
        out[key] = value
    return out


def _read_json(path: Path) -> dict:
    try:
        _ordinary(path, stat.S_IFREG)
        with path.open("rb") as stream:
            data = stream.read(MAX_JSON_BYTES + 1)
        if len(data) > MAX_JSON_BYTES:
            raise ProofInputError("JSON file exceeds 256 KiB.")
        obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_duplicates)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ProofInputError(f"Cannot read bounded JSON: {exc}") from exc
    if not isinstance(obj, dict):
        raise ProofInputError("JSON root must be an object.")
    return obj


def _clean_name(value, pattern, label):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ProofInputError(f"Invalid {label}.")
    return value


def _artifact_parts(value: str) -> tuple[str, ...]:
    if not isinstance(value, str) or not 1 <= len(value) <= 240 or "\\" in value:
        raise ProofInputError("Artifact paths must be short and use forward slashes.")
    parts = tuple(value.split("/"))
    if any(
        not SEGMENT.fullmatch(part) or part in {".", ".."} or part.endswith((".", " "))
        or part.startswith(" ") or WINDOWS_RESERVED.match(part)
        for part in parts
    ):
        raise ProofInputError("Artifact path must name a normal file below the artifact directory.")
    return parts


def read_candidate(path: Path) -> dict:
    src = _read_json(path)
    if type(src.get("schema_version")) is not int or src["schema_version"] != SCHEMA:
        raise ProofInputError("Candidate schema_version must be 1.")
    project = _clean_name(src.get("project"), LABEL, "project name")
    sha = _clean_name(src.get("candidate_sha"), HEX40, "candidate SHA (40 hexadecimal digits)").lower()
    if "baseline_version" in src and "baseline_versions" in src:
        raise ProofInputError("Use baseline_version or baseline_versions, not both.")
    raw_baselines = src.get("baseline_versions", [])
    if "baseline_version" in src:
        raw_baselines = [src["baseline_version"]]
    if not isinstance(raw_baselines, list) or len(raw_baselines) > 4:
        raise ProofInputError("baseline_versions must be a list of no more than four versions.")
    baselines = [
        _clean_name(b, LABEL, "baseline version")
        for b in raw_baselines
    ]
    if len(set(map(str.casefold, baselines))) != len(baselines):
        raise ProofInputError("Baseline versions cannot repeat.")
    artifacts = src.get("artifacts")
    if not isinstance(artifacts, list) or not 1 <= len(artifacts) <= MAX_ARTIFACTS:
        raise ProofInputError("Provide between one and 32 artifacts.")
    seen = set()
    canonical = []
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            raise ProofInputError("Each artifact must be an object.")
        role = artifact.get("role")
        if not isinstance(role, str) or role not in ROLES:
            raise ProofInputError("Artifact role must be setup, portable, or other.")
        rel = "/".join(_artifact_parts(artifact.get("path")))
        if rel.casefold() in seen:
            raise ProofInputError("Artifact paths cannot repeat (including case variants).")
        seen.add(rel.casefold())
        digest = _clean_name(artifact.get("sha256"), HEX64, "artifact SHA-256").lower()
        canonical.append({"role": role, "path": rel, "sha256": digest})
    return {
        "schema_version": SCHEMA,
        "project": project,
        "candidate_sha": sha,
        "baseline_versions": sorted(baselines),
        "artifacts": sorted(canonical, key=lambda row: row["path"]),
    }


def manifest_digest(candidate: dict) -> str:
    data = json.dumps(candidate, sort_keys=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def _ordinary(path: Path, kind: int):
    entry = path.lstat()
    if stat.S_IFMT(entry.st_mode) != kind or (
        getattr(entry, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    ):
        raise OSError("Not an ordinary file or directory (links and reparse points are not read).")
    return entry


def _tree(root: Path, parts: tuple[str, ...]) -> tuple[Path, os.stat_result]:
    here = root
    _ordinary(here, stat.S_IFDIR)
    for part in parts[:-1]:
        here = here / part
        _ordinary(here, stat.S_IFDIR)
    path = here / parts[-1]
    return path, _ordinary(path, stat.S_IFREG)


def _file_identity(st):
    return st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def _same_file_across_stat_sources(path_stat, handle_stat, *, windows: bool) -> bool:
    if not windows:
        return _file_identity(path_stat) == _file_identity(handle_stat)
    # Windows reports executable mode bits from the path extension and can
    # report a different change time for the open handle. Compare attributes
    # which identify the same file across both providers; separately compare
    # complete snapshots from each provider to detect changes during the read.
    def key(st):
        return (st.st_dev, st.st_ino, stat.S_IFMT(st.st_mode), st.st_size, st.st_mtime_ns)

    return bool(path_stat.st_ino and handle_stat.st_ino) and key(path_stat) == key(handle_stat)


def _open_artifact(stack: ExitStack, root: Path, parts: tuple[str, ...], path: Path):
    # On POSIX, anchor each component to the open parent and refuse links at
    # every hop. O_NONBLOCK prevents a raced FIFO from blocking this read.
    if os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"):
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        parent = os.open(root, flags)
        stack.callback(os.close, parent)
        for part in parts[:-1]:
            parent = os.open(part, flags, dir_fd=parent)
            stack.callback(os.close, parent)
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0), dir_fd=parent)
        return stack.enter_context(os.fdopen(fd, "rb"))
    # On Windows, compare path and handle identities before reading, then
    # recheck after the read. This is not a sandbox for hostile live folders.
    return stack.enter_context(path.open("rb"))


def verify_artifact(root: Path, item: dict) -> dict:
    parts = _artifact_parts(item["path"])
    result = dict(item, status="unreadable", actual_sha256=None, size_bytes=None)
    try:
        path, before = _tree(root, parts)
        if not 0 < before.st_size <= MAX_ARTIFACT_BYTES:
            raise OSError("Artifact must be nonempty and no larger than 8 GiB.")
        digest = hashlib.sha256()
        with ExitStack() as stack:
            stream = _open_artifact(stack, root, parts, path)
            opened = os.fstat(stream.fileno())
            if not _same_file_across_stat_sources(before, opened, windows=os.name == "nt"):
                raise OSError("Artifact changed before it was opened.")
            size = 0
            while chunk := stream.read(1024 * 1024):
                size += len(chunk)
                if size > before.st_size:
                    raise OSError("Artifact grew while it was read.")
                digest.update(chunk)
            _, after = _tree(root, parts)
            if size != before.st_size or not (
                _file_identity(os.fstat(stream.fileno())) == _file_identity(opened)
                and _file_identity(after) == _file_identity(before)
            ):
                raise OSError("Artifact changed while it was read.")
    except FileNotFoundError:
        result.update(status="missing", detail="Artifact was not found below the selected directory.")
        return result
    except OSError:
        result.update(detail="Cannot safely read this artifact. Check its type, size, permissions, and whether it changed.")
        return result
    actual = digest.hexdigest()
    result.update(
        status="match" if actual == item["sha256"] else "hash_mismatch",
        actual_sha256=actual,
        size_bytes=size,
    )
    return result


def make_checklist(candidate: dict) -> dict:
    run_key = manifest_digest(candidate)
    checks = []

    def add(key, title, prompt):
        checks.append({"id": f"wd-{run_key}-{key}", "title": title, "kind": "manual", "prompt": prompt})

    if any(row["role"] != "other" for row in candidate["artifacts"]):
        add(
            "environment", "Record Windows environment and artifact identity",
            "In a designated disposable Windows test environment, record Windows build, architecture, "
            "candidate commit, and exact package SHA-256. Do not use the production machine or real user data. "
            "Did you verify the target environment and match the package bytes to the selected candidate?",
        )
    for index, item in enumerate(candidate["artifacts"], 1):
        name = item["path"]
        if item["role"] == "setup":
            add(
                f"{index}-clean", f"Clean install: {name}",
                "From a clean test state, confirm the candidate installs and starts with the expected scope and version.",
            )
            for number, version in enumerate(candidate["baseline_versions"], 1):
                add(
                    f"{index}-upgrade-{number}", f"Upgrade from {version}: {name}",
                    f"From a separate clean test state, install the real {version} baseline and create synthetic settings and data. "
                    "Confirm the candidate upgrades in place, starts, and keeps the expected data and settings.",
                )
            if not candidate["baseline_versions"]:
                add(
                    f"{index}-upgrade-scope", f"Confirm the upgrade baseline: {name}",
                    "Record which shipped versions must be tested. Mark this skipped if the release has an upgrade path "
                    "and the baseline has not been pinned in the candidate manifest.",
                )
            add(
                f"{index}-uninstall", f"Windows uninstall: {name}",
                "Use Windows Apps settings to remove the candidate. Confirm the default keeps user data "
                "where applicable, does not delete unrelated files, and removes the expected installed files.",
            )
        if item["role"] == "portable":
            add(
                f"{index}-portable", f"Portable launch and relocation: {name}",
                "In a disposable environment, check both the installer and launcher icons if this is a PortableApps package. "
                "Start the app from a fresh folder, move that folder, start it again, and confirm that settings stay with it.",
            )
            for number, version in enumerate(candidate["baseline_versions"], 1):
                add(
                    f"{index}-portable-upgrade-{number}", f"Portable upgrade from {version}: {name}",
                    f"Use a test copy of the {version} portable package with synthetic data. "
                    "Confirm the replacement starts and keeps the package's expected Data and settings.",
                )
    return {
        "project_desk": {
            "schema_version": SCHEMA, "candidate_sha": candidate["candidate_sha"],
            "manifest_sha256": run_key, "manual_only": True,
        },
        "checks": checks,
    }


def read_attestations(path: Path | None, checklist: dict) -> tuple[list[dict], str, bool]:
    expected = {c["id"]: c for c in checklist["checks"]}
    statuses = {}
    scope = "not_supplied"
    if path is not None:
        data = _read_json(path)
        if data.get("tool") != "fieldverify" or not isinstance(data.get("results"), list):
            raise ProofInputError("Provide the results.json generated by FieldVerify for this checklist.")
        if not expected:
            raise ProofInputError("This candidate has no generated manual checks to import.")
        rows = data["results"]
        if not rows or len(rows) > len(expected):
            raise ProofInputError("The FieldVerify receipt does not match this candidate's generated checks.")
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                raise ProofInputError("Invalid FieldVerify result row.")
            check_id = row["id"]
            if check_id not in expected or check_id in statuses or row.get("kind") != "manual":
                raise ProofInputError("Receipt has a foreign, duplicate, or non-manual check.")
            value = row.get("status")
            if not isinstance(value, str) or value not in MANUAL_STATUSES:
                raise ProofInputError("Unknown FieldVerify manual status.")
            statuses[check_id] = value
        environment = data.get("machine")
        scope = (
            "reported_windows"
            if isinstance(environment, dict) and environment.get("system") == "Windows"
            else "not_reported_windows"
        )
    rows = [
        {"id": key, "title": check["title"], "status": statuses.get(key, "NOT_RECORDED"),
         "evidence": "operator_attestation_only" if key in statuses else "none"}
        for key, check in expected.items()
    ]
    return rows, scope, scope == "not_reported_windows" or any(r["status"] == "FAIL" for r in rows)


def report(candidate: dict, expected_sha: str, root: Path, field_results: Path | None = None):
    expected_sha = _clean_name(expected_sha, HEX40, "expected SHA (40 hexadecimal digits)").lower()
    if candidate["candidate_sha"] != expected_sha:
        return {
            "schema_version": SCHEMA, "project": candidate["project"], "candidate_sha": candidate["candidate_sha"],
            "expected_sha": expected_sha, "identity": "commit_mismatch", "artifacts": [], "manual_checks": [],
            "field_report_scope": "not_checked", "native_windows_verified": False,
            "release_readiness_determined": False,
        }, None, 1
    try:
        _ordinary(root, stat.S_IFDIR)
        root = root.resolve(strict=True)
        _ordinary(root, stat.S_IFDIR)
    except OSError as exc:
        raise ProofInputError("Artifact directory must be an existing ordinary directory.") from exc
    blobs = [verify_artifact(root, a) for a in candidate["artifacts"]]
    checklist = make_checklist(candidate)
    rows, field_scope, field_failed = read_attestations(field_results, checklist)
    matched = all(a["status"] == "match" for a in blobs)
    return {
        "schema_version": SCHEMA, "project": candidate["project"], "candidate_sha": candidate["candidate_sha"],
        "expected_sha": expected_sha, "manifest_sha256": manifest_digest(candidate), "identity": "commit_matches",
        "artifact_hashes_match": matched, "artifacts": blobs, "manual_checks": rows,
        "field_report_scope": field_scope, "native_windows_verified": False,
        "release_readiness_determined": False,
        "limitations": [
            "Hash checks compare local bytes to a supplied manifest; they do not establish origin, signatures, or runtime behavior.",
            "A FieldVerify receipt records operator answers and reported platform, not independent native Windows proof.",
            "No installer, VM, or release action was run.",
        ],
    }, checklist if matched else None, 0 if matched and not field_failed else 1


def _markdown(result: dict) -> str:
    lines = [
        f"# Windows proof: {result['project']}",
        "", f"- Candidate: {result['candidate_sha']}",
        f"- Expected commit: {result['expected_sha']}",
        f"- Commit identity: {result['identity'].replace('_', ' ')}",
    ]
    if result.get("artifacts"):
        lines.extend(["", "## Artifact SHA-256 checks", ""])
        for a in result["artifacts"]:
            lines.append(f"- {a['path']}: {a['status'].replace('_', ' ')}")
            if a["status"] == "hash_mismatch":
                lines.extend((f"  - Expected: {a['sha256']}", f"  - Actual: {a['actual_sha256']}"))
    if result.get("manual_checks"):
        lines.extend(["", f"## Manual checks ({result['field_report_scope'].replace('_', ' ')})", ""])
        lines.extend(f"- {r['title']}: {r['status']} ({r['evidence'].replace('_', ' ')})"
                     for r in result["manual_checks"])
    lines.extend([
        "", "**Native Windows proof was not independently verified. Release readiness was not determined.**",
    ])
    if result.get("limitations"):
        lines.extend(["", *[f"- {note}" for note in result["limitations"]]])
    return "\n".join(lines)


def _emit_checklist(path: Path, checklist: dict) -> None:
    encoded = json.dumps(checklist, indent=2, ensure_ascii=True) + "\n"
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded)
    except OSError as exc:
        raise ProofInputError(f"Cannot create checklist without overwriting a file: {exc}") from exc


def _run(args) -> int:
    try:
        candidate = read_candidate(args.candidate)
        result, checklist, status = report(candidate, args.expected_sha, args.artifact_dir, args.field_results)
        if args.checklist_out is not None:
            if checklist is not None:
                _emit_checklist(args.checklist_out, checklist)
            else:
                print("Checklist not created: candidate identity or artifact bytes did not match.", file=sys.stderr)
        if args.format == "json":
            print(json.dumps(result, indent=2, ensure_ascii=True))
        else:
            print(_markdown(result))
        return status
    except ProofInputError as exc:
        print(f"proof: {exc}", file=sys.stderr)
        return 2


def register(subparsers) -> argparse.ArgumentParser:
    parser = subparsers.add_parser(
        "proof", help="Check local package hashes and prepare manual Windows verification.",
        description="Compare artifact bytes to a manifest and record manual evidence without running installers.",
        epilog="Exit 0 means the identity/hash checks passed and no supplied manual check failed. "
               "It does not mean the app passed Windows verification or is safe to publish.",
    )
    parser.add_argument("candidate", type=Path, help="Candidate manifest (schema version 1).")
    parser.add_argument("--expected-sha", required=True, help="Full expected Git commit SHA, from a separate source.")
    parser.add_argument("--artifact-dir", required=True, type=Path, help="Directory containing staged artifacts.")
    parser.add_argument("--checklist-out", type=Path, help="Create a manual-only FieldVerify checklist; never overwrite.")
    parser.add_argument("--field-results", type=Path, help="Read the FieldVerify results.json for this checklist.")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.set_defaults(handler=_run)
    return parser


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="windows_proof.py")
    register(parser.add_subparsers(required=True))
    args = parser.parse_args()
    raise SystemExit(args.handler(args))
