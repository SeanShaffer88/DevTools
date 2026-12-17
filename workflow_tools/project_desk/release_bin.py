"""Read-only staged payload comparison. Run through project_desk.py release-bin."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import unicodedata

MAX_ENTRIES = 10_000
MAX_BYTES = 8 * 1024**3
MAX_DEPTH = 32
PLAN_BYTES = 1024**2
CHUNK = 1024**2
RESERVED = re.compile(r"(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[0-9¹²³]|LPT[0-9¹²³])$")


def component(name):
    if (not name or name in {".", ".."} or name.endswith((" ", "."))
            or any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF
                   or c in '<>:"\\|?*' for c in name)
            or RESERVED.fullmatch(name.split(".")[0].rstrip(" ").upper())):
        raise ValueError(f"Unsafe Windows path component: {name!r}")
    return unicodedata.normalize("NFC", name.casefold())


def checked(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Symbolic link or reparse point: {str(path)!r}")
    return info


def local_path(raw):
    value = os.fspath(raw)
    if value.startswith(("\\\\", "//")):
        raise ValueError("Network and device paths are not supported")
    path = Path(value)
    if ".." in path.parts:
        raise ValueError("Parent traversal is not supported")
    path = path.absolute()
    if os.name == "nt":
        import ctypes
        if not re.fullmatch(r"[A-Za-z]:\\", path.anchor) or ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor)) not in (2, 3, 5, 6):
            raise ValueError("Only local Windows drives are supported")
    for parent in reversed(path.parents):
        if not stat.S_ISDIR(checked(parent).st_mode):
            raise ValueError(f"Not a directory: {str(parent)!r}")
    return path


def signature(info):
    base = info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns
    # Windows may report different ctime semantics for a path vs. an open handle.
    return base if os.name == "nt" else base + (info.st_ctime_ns,)


def inventory(root, aliases):
    files = {}
    total = entries = 0

    def walk(directory, prefix, keys, before):
        nonlocal total, entries
        with os.scandir(directory) as siblings:
            for entry in siblings:
                entries += 1
                parts = prefix + (entry.name,)
                if entries > MAX_ENTRIES or len(parts) > MAX_DEPTH:
                    raise ValueError("Directory exceeds entry or depth limit")
                rel = "/".join(parts)
                canonical = keys + (component(entry.name),)
                path = directory / entry.name
                info = checked(path)
                kind = "directory" if stat.S_ISDIR(info.st_mode) else "file"
                prior = aliases.setdefault(canonical, (rel, kind))
                if prior != (rel, kind):
                    raise ValueError(f"Case, Unicode, or file/directory collision: {prior!r}, {(rel, kind)!r}")
                if kind == "directory":
                    walk(path, parts, canonical, info)
                    continue
                if not stat.S_ISREG(info.st_mode):
                    raise ValueError(f"Not a regular file: {rel!r}")
                if total + info.st_size > MAX_BYTES:
                    raise ValueError("Directory exceeds byte limit")
                digest = hashlib.sha256()
                left = info.st_size
                with path.open("rb") as file:
                    if signature(os.fstat(file.fileno())) != signature(info):
                        raise ValueError(f"File changed before reading: {rel!r}")
                    while left:
                        data = file.read(min(CHUNK, left))
                        if not data:
                            raise ValueError(f"File size changed: {rel!r}")
                        digest.update(data)
                        left -= len(data)
                    if file.read(1) or signature(os.fstat(file.fileno())) != signature(info):
                        raise ValueError(f"File changed while reading: {rel!r}")
                if signature(checked(path)) != signature(info):
                    raise ValueError(f"File changed after reading: {rel!r}")
                total += info.st_size
                files[rel] = digest.hexdigest()
        if signature(checked(directory)) != signature(before):
            raise ValueError(f"Directory changed during scan: {str(directory)!r}")

    root_info = checked(root)
    if not stat.S_ISDIR(root_info.st_mode):
        raise ValueError("Both inputs must be directories")
    walk(root, (), (), root_info)
    return files


def reviewed(raw):
    if raw is None:
        return {}
    path = local_path(raw)
    if not stat.S_ISREG(checked(path).st_mode):
        raise ValueError("Expectation file must be a regular file")
    with path.open("rb") as file:
        data = file.read(PLAN_BYTES + 1)
    if len(data) > PLAN_BYTES:
        raise ValueError("Expectation file exceeds byte limit")

    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"Duplicate JSON key: {key!r}")
            obj[key] = value
        return obj

    rows = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(rows, list) or len(rows) > MAX_ENTRIES:
        raise ValueError("Expectations must be a bounded list of exact differences")
    items = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"path", "before", "after"}:
            raise ValueError("Expectation must have path, before and after")
        rel, before, after = row["path"], row["before"], row["after"]
        if not isinstance(rel, str) or len(rel.split("/")) > MAX_DEPTH:
            raise ValueError("Invalid expectation path")
        for part in rel.split("/"):
            component(part)
        if before == after or any(value is not None and (
                not isinstance(value, str) or not re.fullmatch("[a-f0-9]{64}", value))
                for value in (before, after)) or rel in items:
            raise ValueError(f"Invalid or duplicate expectation for {rel!r}")
        items[rel] = (before, after)
    return items


def compare(baseline, candidate, expectations):
    old_root, new_root = local_path(baseline), local_path(candidate)
    old_info, new_info = checked(old_root), checked(new_root)
    if (old_root == new_root or os.path.samestat(old_info, new_info)
            or old_root in new_root.parents or new_root in old_root.parents):
        raise ValueError("Choose two distinct, non-nested staging directories")
    plan = reviewed(expectations)
    aliases = {}
    before, after = inventory(old_root, aliases), inventory(new_root, aliases)
    if not before or not after:
        raise ValueError("An empty staging directory cannot establish comparison evidence")
    rows = []
    matched = set()
    for path in sorted(before.keys() | after.keys()):
        a, b = before.get(path), after.get(path)
        change = ("unchanged" if a == b else "added" if a is None else
                  "missing" if b is None else "changed")
        expected = a != b and plan.get(path) == (a, b)
        if expected:
            matched.add(path)
        rows.append(dict(path=path, status=change, expected=expected, before=a, after=b))
    unmatched = sorted(plan.keys() - matched)
    unexpected = any(row["status"] != "unchanged" and not row["expected"] for row in rows)
    return dict(schema_version=1, status="differences" if unexpected or unmatched else "matches_review",
                files=rows, unmatched_expectations=unmatched)


def register(subparsers):
    parser = subparsers.add_parser("release-bin", help="Compare two staged directories without running their files")
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--expectations", help="Optional reviewed JSON list of exact changes")
    parser.set_defaults(handler=run)


def run(args):
    try:
        result = compare(args.baseline, args.candidate, args.expectations)
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps(dict(schema_version=1, status="unverifiable", error=str(exc))))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "matches_review" else 1
