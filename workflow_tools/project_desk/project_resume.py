"""Create a short, read-only handoff from one explicitly selected Git checkout."""

from __future__ import annotations

import argparse
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import unicodedata


_GIT_TIMEOUT = 8.0
_STATUS_LIMIT = 2 * 1024 * 1024
_LOG_LIMIT = 64 * 1024
_HANDOFF_LIMIT = 16 * 1024
_OID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_RESERVED = ("last_verification", "next_step")
_ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\))")
_URI = re.compile(r"(?i)\b[a-z][a-z0-9+.-]{1,25}://[^\s<>\x22']+")
_SCP_REMOTE = re.compile(r"(?<![\w.@+-])[\w.+-]{1,64}@[\w.-]{1,255}:[^\s<>\x22']+")
_CREDENTIAL = re.compile(
    r"(?i)\b(?:bearer|basic)\s+[^\s,;<>]+"
    r"|\b(?:api[_ -]?key|token|password|passwd|pwd|secret|authorization|cookie|credential|access[_ -]?key)"
    r"[\x22']?\s*[:=]\s*(?:\x22[^\x22]*\x22|'[^']*'|[^\s,;<>]+)"
    r"|\b(?:gh[pousr]_|github_pat_|sk-(?:proj-|ant-)?|AKIA|ASIA)[A-Za-z0-9_-]{10,}"
    r"|\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]+"
)
# Prefer over-redaction to emitting private path text. Spaces in absolute
# Windows and POSIX paths are legitimate, so keep consuming to punctuation.
_ABS_PATH = re.compile(
    r"(?<![\w:/\\.-])(?:[A-Za-z]:[/\\]|[/\\]{2}|~[/\\]|/)[^\r\n\x22'<>|,;]+"
)


class ResumeError(ValueError):
    """A safe, user-readable error that does not expose Git output or paths."""


def _safe_text(value: str, limit: int) -> str:
    value = _ANSI.sub("", value)
    value = "".join(
        " " if char.isspace() else char
        for char in value
        if char.isspace() or not unicodedata.category(char).startswith("C")
    )
    value = _URI.sub("[URL omitted]", value)
    value = _SCP_REMOTE.sub("[remote omitted]", value)
    value = _CREDENTIAL.sub("[credential omitted]", value)
    value = _ABS_PATH.sub("[path omitted]", value)
    value = " ".join(value.split())
    return value[: limit - 1] + "…" if len(value) > limit else value


def _safe_local_path(raw: str, *, directory: bool) -> Path:
    kind = "checkout folder" if directory else "handoff file"
    if not raw or raw.replace("\\", "/").startswith("//"):
        raise ResumeError(f"Select a local {kind}, not a network path.")
    try:
        path = Path(raw).expanduser().resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise ResumeError(f"Cannot open the selected local {kind}.") from None
    if str(path).replace("\\", "/").startswith("//"):
        raise ResumeError(f"Select a local {kind}, not a network path.")
    try:
        exists = path.is_dir() if directory else path.is_file()
    except OSError:
        raise ResumeError(f"Cannot open the selected local {kind}.") from None
    if not exists:
        raise ResumeError(f"Select an existing {kind}.")
    return path


def _trusted_git(repo: Path) -> Path:
    # Do not let implicit Windows current-directory resolution or a repo-local
    # Git shim replace the executable. Use only absolute, configured PATH entries.
    name = "git.exe" if os.name == "nt" else "git"
    for entry in os.get_exec_path():
        directory = Path(entry.strip('"'))
        if not directory.is_absolute():
            continue
        try:
            candidate = (directory / name).resolve(strict=True)
            if not candidate.is_relative_to(repo) and candidate.is_file() and os.access(candidate, os.X_OK):
                return candidate
        except (OSError, RuntimeError, ValueError):
            continue
    raise ResumeError("Git was not found on PATH outside the selected checkout.")


def _git_environment(*, read_newline_config: bool = False) -> dict[str, str]:
    # Ignore repo/index overrides, command tracing, and all user-injected Git env
    # configuration. No credentials are needed for local Git metadata.
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_PROTOCOL_FROM_USER="0",
    )
    if not read_newline_config:
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return env


_NEWLINE_CHOICES = {
    "core.autocrlf": {"true": "true", "false": "false", "input": "input",
                      "yes": "true", "no": "false", "on": "true", "off": "false",
                      "1": "true", "0": "false"},
    "core.eol": {"lf": "lf", "crlf": "crlf", "native": "native"},
}
_FILTER_KEYS = ["config", "--includes", "--name-only", "--get-regexp", r"^filter\..*\.(clean|process)$"]


def _git(executable: Path, repo: Path, arguments: list[str], limit: int) -> bytes:
    newline_query = (len(arguments) == 4 and arguments[:3] == ["config", "--no-includes", "--get"]
                     and arguments[-1] in _NEWLINE_CHOICES)
    config_query = newline_query or arguments == _FILTER_KEYS
    command = [
        os.fspath(executable), "--no-pager", "-C", os.fspath(repo),
        "-c", "core.fsmonitor=false",
        "-c", "core.hooksPath=" + os.devnull,
        "-c", "core.untrackedCache=false",
        "-c", "maintenance.auto=false",
        "-c", "gc.auto=0",
        "-c", "color.ui=false",
        *arguments,
    ]
    deadline = time.monotonic() + _GIT_TIMEOUT
    try:
        child = subprocess.Popen(
            command,
            cwd=executable.parent,
            env=_git_environment(read_newline_config=newline_query),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        raise ResumeError("Git could not start.") from None

    data = bytearray()
    errors: list[OSError] = []
    assert child.stdout is not None
    pipe = child.stdout

    def read() -> None:
        try:
            while len(data) <= limit:
                part = pipe.read(min(65536, limit + 1 - len(data)))
                if not part:
                    return
                data.extend(part)
        except OSError as exc:
            errors.append(exc)

    reader = threading.Thread(target=read, daemon=True)
    try:
        reader.start()
        reader.join(max(0.0, deadline - time.monotonic()))
        if reader.is_alive():
            raise ResumeError("Git did not answer within the time limit.")
        if len(data) > limit:
            raise ResumeError("Git returned too much data for a short handoff.")
        if errors:
            raise ResumeError("Could not read Git's result.")
        try:
            code = child.wait(timeout=max(0.0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            raise ResumeError("Git did not answer within the time limit.") from None
        if code and not (config_query and code == 1):
            raise ResumeError("Git could not read the selected checkout.")
        return bytes(data)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
        # The child normally owns the only write end. Do not block closing the
        # buffered stream if another process managed to inherit that descriptor.
        if reader.is_alive():
            reader.join(0.1)
        if not reader.is_alive():
            pipe.close()


def _newline_flags(executable: Path, repo: Path) -> list[str]:
    flags = []
    for key, choices in _NEWLINE_CHOICES.items():
        result = _git(executable, repo, ["config", "--no-includes", "--get", key], 128)
        try:
            value = result.decode("ascii").strip().lower()
        except UnicodeDecodeError:
            continue
        if value in choices:
            flags.extend(("-c", key + "=" + choices[value]))
    return flags


def _parse_status(data: bytes) -> dict:
    records = iter(data.split(b"\0"))
    metadata: dict[bytes, bytes] = {}
    staged = modified = untracked = conflicted = 0
    for record in records:
        if not record:
            continue
        if record.startswith(b"# "):
            name, separator, value = record[2:].partition(b" ")
            if separator:
                metadata[name] = value
            continue
        kind = record[:2]
        if kind in (b"1 ", b"2 "):
            state = record[2:4]
            if len(state) != 2:
                raise ResumeError("Git returned an incomplete status record.")
            staged += state[0:1] != b"."
            modified += state[1:2] != b"."
            if kind == b"2 " and not next(records, None):
                raise ResumeError("Git returned an incomplete rename record.")
        elif kind == b"u ":
            conflicted += 1
        elif kind == b"? ":
            untracked += 1
        elif kind != b"! ":
            raise ResumeError("Git returned an unsupported status record.")

    raw_head = metadata.get(b"branch.oid", b"").decode("ascii", "replace")
    raw_branch = metadata.get(b"branch.head", b"").decode("utf-8", "replace")
    if not raw_branch or (raw_head != "(initial)" and _OID.fullmatch(raw_head) is None):
        raise ResumeError("Could not verify the checkout's branch and HEAD.")
    ahead = behind = None
    counts = re.fullmatch(rb"\+([0-9]{1,12}) -([0-9]{1,12})", metadata.get(b"branch.ab", b""))
    if counts:
        ahead, behind = map(int, counts.groups())
    return {
        "head": None if raw_head == "(initial)" else raw_head,
        "branch": None if raw_branch == "(detached)" else _safe_text(raw_branch, 120),
        "state": "unborn" if raw_head == "(initial)" else ("detached" if raw_branch == "(detached)" else "branch"),
        "upstream": {"configured": b"branch.upstream" in metadata, "ahead": ahead, "behind": behind},
        "changes": {
            "clean": not (staged or modified or untracked or conflicted),
            "staged": staged,
            "unstaged": modified,
            "untracked_entries": untracked,
            "conflicted": conflicted,
        },
    }


def _parse_log(data: bytes) -> list[dict]:
    tokens = data.split(b"\0")
    if tokens[-1] == b"":
        tokens.pop()
    if len(tokens) % 3:
        raise ResumeError("Git returned an incomplete log record.")
    recent = []
    for i in range(0, len(tokens), 3):
        oid, date, subject = (part.decode("utf-8", "replace") for part in tokens[i:i + 3])
        if _OID.fullmatch(oid) is None or _DATE.fullmatch(date) is None:
            raise ResumeError("Git returned an invalid commit record.")
        recent.append({"oid": oid[:12], "date": date, "subject": _safe_text(subject, 180)})
    return recent


def _read_handoff(raw: str) -> dict[str, str]:
    path = _safe_local_path(raw, directory=False)

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ResumeError("The handoff has a repeated field.")
            result[key] = value
        return result

    try:
        with path.open("rb") as file:
            data = file.read(_HANDOFF_LIMIT + 1)
        if len(data) > _HANDOFF_LIMIT:
            raise ResumeError("Keep the handoff JSON at or below 16 KiB.")
        handoff = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    except ResumeError:
        raise
    except (OSError, ValueError, RecursionError):
        raise ResumeError("The selected handoff must be valid UTF-8 JSON.") from None
    if not isinstance(handoff, dict) or not handoff or handoff.keys() - _RESERVED:
        raise ResumeError("Use only the last_verification and next_step handoff fields.")
    if any(not isinstance(value, str) or not value.strip() for value in handoff.values()):
        raise ResumeError("Use non-empty text for each handoff field.")
    return {key: _safe_text(handoff[key], 360) for key in _RESERVED if key in handoff}


def snapshot(repo: str, handoff: str | None = None, commits: int = 4) -> dict:
    """Read bounded metadata without touching the selected checkout's index."""
    if not isinstance(commits, int) or not 0 <= commits <= 10:
        raise ResumeError("Request between 0 and 10 commits.")
    notes = _read_handoff(handoff) if handoff is not None else None
    path = _safe_local_path(repo, directory=True)
    git = _trusted_git(path)
    # Verify the supplied directory itself is the checkout root. Do not
    # accidentally report on an enclosing repository discovered by Git.
    prefix = _git(git, path, ["rev-parse", "--show-prefix"], 4096)
    if prefix.strip():
        raise ResumeError("Select the checkout root, not a folder inside it.")
    if _git(git, path, _FILTER_KEYS, 16 * 1024).strip():
        raise ResumeError("The selected checkout configures an external Git filter. Project Resume did not run it.")
    summary = _parse_status(_git(git, path, [
        *_newline_flags(git, path), "status", "--porcelain=v2", "-z", "--branch",
        "--untracked-files=normal", "--ignore-submodules=dirty",
    ], _STATUS_LIMIT))
    summary["recent_commits"] = []
    if summary["head"] and commits:
        summary["recent_commits"] = _parse_log(_git(git, path, [
            "log", "--no-show-signature", "--no-notes", "--no-patch", "--no-mailmap",
            "-z", "--format=%H%x00%cs%x00%s", "-n", str(commits), summary["head"], "--",
        ], _LOG_LIMIT))
    summary["handoff"] = notes
    summary["limits"] = [
        "No remote check was made. Ahead and behind counts use cached refs.",
        "Untracked folders may count as one entry. Submodule working files were not checked.",
        "Handoff text, when supplied, is not verification evidence.",
        "Newline settings are limited to Git's built-in options; custom global filters and config includes are not used for status.",
    ]
    return summary


def _plain_markdown(text: str) -> str:
    return re.sub(r"([\\`*_[\]#|!~])", r"\\\1", html.escape(text, quote=False))


def to_markdown(data: dict) -> str:
    lines = ["# Project Resume", ""]
    if data["state"] == "detached":
        lines.append("- Branch: detached HEAD")
    else:
        lines.append("- Branch: " + _plain_markdown(data["branch"] or "(unknown)"))
    lines.append(f"- HEAD: {data['head'] or 'No commit yet'}")
    state = data["changes"]
    counters = (
        f"{state['staged']} staged, {state['unstaged']} unstaged, "
        f"{state['untracked_entries']} untracked entries, {state['conflicted']} conflicts"
    )
    lines.append("- Working tree: " + ("clean" if state["clean"] else counters))
    upstream = data["upstream"]
    if upstream["ahead"] is not None:
        lines.append(f"- Cached upstream: {upstream['ahead']} ahead, {upstream['behind']} behind")
    elif upstream["configured"]:
        lines.append("- Cached upstream: counts unavailable")
    else:
        lines.append("- Cached upstream: not configured")
    if data["recent_commits"]:
        lines += ["", "## Recent commits", ""]
        for commit in data["recent_commits"]:
            lines.append(
                f"- {commit['date']} · {commit['oid']} · "
                + _plain_markdown(commit["subject"] or "(no subject)")
            )
    if data["handoff"]:
        lines += ["", "## Supplied handoff", ""]
        for field, label in (("last_verification", "Last verification"), ("next_step", "Next step")):
            if field in data["handoff"]:
                lines.append(f"- {label}: " + _plain_markdown(data["handoff"][field]))
    lines += ["", " ".join(data["limits"])]
    return "\n".join(lines)


def _count(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("enter a number from 0 to 10") from None
    if not 0 <= number <= 10:
        raise argparse.ArgumentTypeError("enter a number from 0 to 10")
    return number


def handler(args: argparse.Namespace) -> int:
    try:
        data = snapshot(args.repo, args.handoff, args.commits)
    except ResumeError as exc:
        print(f"Project Resume: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(data, ensure_ascii=True, indent=2))
    else:
        print(to_markdown(data))
    return 0


def register(subparsers) -> None:
    parser = subparsers.add_parser("resume", help="Summarize one local Git checkout")
    parser.add_argument("--repo", required=True, help="Path to the selected checkout root")
    parser.add_argument("--handoff", help="Path to an optional small JSON handoff")
    parser.add_argument("--commits", type=_count, default=4, help="Number of commits to include (0–10)")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.set_defaults(handler=handler)


if __name__ == "__main__":
    root = argparse.ArgumentParser(description=__doc__)
    register(root.add_subparsers(dest="command", required=True))
    parsed = root.parse_args()
    raise SystemExit(parsed.handler(parsed))
