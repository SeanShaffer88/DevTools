"""Check manifests and relative Markdown links across the repository.

Usage: python tests/check_knowledge.py [repo-root]
Exit code 0 = clean, 1 = problems found (each one is printed).
"""
import json
import re
import sys
from pathlib import Path, PurePosixPath

SKIP_PARTS = {".git", ".pytest_cache", "vendor", "node_modules", "__pycache__"}
SKIP_FILES = {"ai-bundle.md"}  # generated; links point at the original files
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def _manifest_references(document):
    references = []
    files = document.get("files", [])
    if isinstance(files, list):
        for item in files:
            if isinstance(item, str):
                references.append(item)
            elif isinstance(item, dict) and isinstance(item.get("path"), str):
                references.append(item["path"])
    for key in ("startHere", "readingOrder"):
        values = document.get(key, [])
        if isinstance(values, list):
            references.extend(value for value in values if isinstance(value, str))
    return sorted(set(references))


def check_manifest(root, manifest, problems):
    domain_root = manifest.parent
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"{manifest.relative_to(root).as_posix()}: cannot read manifest: {exc}")
        return
    if not isinstance(data, dict):
        problems.append(f"{manifest.relative_to(root).as_posix()}: manifest root is not an object")
        return

    domain = "" if domain_root == root else domain_root.name
    for rel in _manifest_references(data):
        normalized = rel.replace("\\", "/")
        candidate = PurePosixPath(normalized)
        if (
            not candidate.parts
            or candidate.is_absolute()
            or any(part in {"", ".", ".."} for part in candidate.parts)
        ):
            problems.append(f"{manifest.relative_to(root).as_posix()} has unsafe path: {rel}")
            continue
        if not domain and normalized.startswith("development/acquisitions/payloads/"):
            # Large acquisition blobs are intentionally excluded from sparse CI checkouts.
            continue
        if not domain or domain == "development" or candidate.parts[0] == domain:
            # The root and development manifests inventory repository-root-relative
            # paths; other domain manifests usually use paths relative to their folder.
            target = root.joinpath(*candidate.parts)
            boundary = root
        else:
            target = domain_root.joinpath(*candidate.parts)
            boundary = domain_root
        resolved = target.resolve(strict=False)
        resolved_boundary = boundary.resolve(strict=False)
        if resolved != resolved_boundary and resolved_boundary not in resolved.parents:
            problems.append(f"{manifest.relative_to(root).as_posix()} path escapes its domain: {rel}")
        elif not target.is_file():
            problems.append(f"{manifest.relative_to(root).as_posix()} lists missing file: {rel}")

    if manifest.parent == root:
        domains = data.get("domains", [])
        if not isinstance(domains, list):
            problems.append("manifest.json domains must be a list")
        else:
            for entry in domains:
                if not isinstance(entry, dict):
                    problems.append("manifest.json contains a non-object domain entry")
                    continue
                for key in ("folder", "manifest", "bundle", "toolbox"):
                    rel = entry.get(key)
                    if not isinstance(rel, str):
                        continue
                    candidate = PurePosixPath(rel.replace("\\", "/").rstrip("/"))
                    if candidate.is_absolute() or any(
                        part in {"", ".", ".."} for part in candidate.parts
                    ):
                        problems.append(f"manifest.json has unsafe {key} path: {rel}")
                        continue
                    target = root.joinpath(*candidate.parts)
                    expected_type = "dir" if key in {"folder", "toolbox"} else "file"
                    if expected_type == "dir" and not target.is_dir():
                        problems.append(f"manifest.json lists missing domain folder: {rel}")
                    elif expected_type == "file" and not target.is_file():
                        problems.append(f"manifest.json lists missing {key}: {rel}")


def check_links(root, md, problems):
    try:
        text = md.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        problems.append(f"{md.relative_to(root).as_posix()}: cannot read Markdown: {exc}")
        return
    text = re.sub(r"```.*?```", "", text, flags=re.S)  # ignore code blocks
    for target in LINK.findall(text):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
            continue  # URL, mailto:, or in-page anchor
        target = target.split("#", 1)[0]
        if not target:
            continue
        if not (md.parent / target).exists():
            problems.append(f"{md.relative_to(root).as_posix()}: broken link -> {target}")


def main(argv):
    root = Path(argv[1] if len(argv) > 1 else Path(__file__).resolve().parents[1]).resolve()
    if not root.is_dir():
        print(f"repository root does not exist: {root}")
        return 1
    problems = []
    manifests = [root / "manifest.json", *sorted(root.glob("*/manifest.json"))]
    for manifest in manifests:
        check_manifest(root, manifest, problems)
    md_files = []
    for path in root.rglob("*.md"):
        relative = path.relative_to(root)
        if SKIP_PARTS.intersection(relative.parts) or path.name in SKIP_FILES:
            continue
        md_files.append(path)
    for md in md_files:
        check_links(root, md, problems)
    for line in problems:
        print(line)
    print(f"checked {len(manifests)} manifests and {len(md_files)} Markdown files; {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
