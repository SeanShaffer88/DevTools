#!/usr/bin/env python3
"""Safely copy selected first-party skills/rules into a project.

Dry-run by default. Existing files are never overwritten. Only catalog entries
whose sources are inside ai-resources/local-skills or local-rules are accepted.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path, PurePosixPath

AI_RESOURCES = Path(__file__).resolve().parents[1]
REPO_ROOT = AI_RESOURCES.parent
INSTALLABLES_PATH = AI_RESOURCES / "installables.json"


def _within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _resource_paths(item: dict, project_root: Path) -> tuple[Path, Path]:
    if item.get("kind") not in {"skill", "rules"}:
        raise ValueError(f"{item.get('id')}: only local skills and rules can be copied")
    install = item.get("install", {})
    source_rel = install.get("source_path")
    if not isinstance(source_rel, str):
        raise ValueError(f"{item.get('id')}: missing local source path")

    rel = PurePosixPath(source_rel)
    if rel.is_absolute() or ".." in rel.parts or "\\" in source_rel:
        raise ValueError(f"{item.get('id')}: unsafe source path")

    if item.get("kind") == "skill":
        if (
            len(rel.parts) != 4
            or rel.parts[:2] != ("ai-resources", "local-skills")
            or rel.parts[3] != "SKILL.md"
        ):
            raise ValueError(f"{item.get('id')}: skill source is outside the approved local skills folder")
        resource_name = rel.parts[2]
        dest_rel = Path(".agents") / "skills" / resource_name / "SKILL.md"
        approved_root = (AI_RESOURCES / "local-skills").resolve(strict=True)
    elif item.get("kind") == "rules":
        if (
            len(rel.parts) != 3
            or rel.parts[:2] != ("ai-resources", "local-rules")
            or not rel.parts[2].startswith("AGENTS.")
            or not rel.parts[2].endswith(".md")
        ):
            raise ValueError(f"{item.get('id')}: rule source is outside the approved local rules folder")
        dest_rel = Path(".agents") / "rules" / "DevTools" / rel.parts[2]
        approved_root = (AI_RESOURCES / "local-rules").resolve(strict=True)
    source = REPO_ROOT
    for part in rel.parts:
        source = source / part
        if source.is_symlink():
            raise ValueError(f"{item.get('id')}: symbolic-link sources are not allowed")
    source = source.resolve(strict=True)
    if not _within(source, approved_root) or not source.is_file():
        raise ValueError(f"{item.get('id')}: source file is missing or outside the approved folder")

    destination = project_root / dest_rel
    destination = Path(os.path.abspath(destination))
    if not _within(destination, project_root):
        raise ValueError(f"{item.get('id')}: destination escapes the project folder")
    return source, destination


def _check_destination_parents(destination: Path, project_root: Path) -> None:
    current = project_root
    parts = destination.relative_to(project_root).parts[:-1]
    for part in parts:
        current = current / part
        if current.exists():
            if current.is_symlink():
                raise ValueError(f"Refusing to write through a symbolic link: {current}")
            resolved = current.resolve(strict=True)
            if not _within(resolved, project_root):
                raise ValueError(f"Refusing to write outside the project folder: {current}")


def copy_resources(project_path: Path, resource_ids: list[str], apply: bool = False) -> int:
    if not project_path.is_dir():
        raise ValueError(f"Project folder not found: {project_path}")
    project_root = project_path.resolve(strict=True)
    items = json.loads(INSTALLABLES_PATH.read_text(encoding="utf-8")).get("items", [])
    by_id = {item.get("id"): item for item in items}

    errors = [resource_id for resource_id in resource_ids if resource_id not in by_id]
    if errors:
        raise ValueError("Unknown resource ID(s): " + ", ".join(errors))

    success_count = 0
    for resource_id in dict.fromkeys(resource_ids):
        item = by_id[resource_id]
        source, destination = _resource_paths(item, project_root)
        _check_destination_parents(destination, project_root)

        if destination.exists():
            print(f"[SKIP] Exists; left unchanged: {destination}")
            continue
        if not apply:
            print(f"[DRY-RUN] Would copy {resource_id}: {source} -> {destination}")
            continue

        destination.parent.mkdir(parents=True, exist_ok=True)
        _check_destination_parents(destination, project_root)
        if destination.exists():
            print(f"[SKIP] Exists; left unchanged: {destination}")
            continue

        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        try:
            with os.fdopen(fd, "wb") as out_file, source.open("rb") as in_file:
                out_file.write(in_file.read())
        except Exception:
            try:
                destination.unlink(missing_ok=True)
            except OSError:
                pass
            raise

        print(f"[COPIED] {resource_id}: {destination}")
        success_count += 1

    if not apply:
        print("Dry-run only. Pass --apply to copy; existing files are never overwritten.")
    return success_count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Copy selected DevTools local skills/rules; dry-run by default.")
    parser.add_argument("--project", type=Path, required=True, help="Existing project directory.")
    parser.add_argument("--resource", action="append", required=True, help="Installable resource ID (repeatable).")
    parser.add_argument("--apply", action="store_true", help="Create directories and copy files; never overwrites.")
    args = parser.parse_args(argv)

    try:
        copy_resources(args.project, args.resource, apply=args.apply)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
