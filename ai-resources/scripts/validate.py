#!/usr/bin/env python3
"""Validate resources.json, installables.json, and profiles.json:
- required fields, https URLs, no unexpected duplicate URLs/IDs
- category markdown files exist
- every profile reference resolves to a real installables.json item
- env_vars contain names only (never values) and no ARM64-only targets
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).parent.parent
ALLOW_DUP = {"https://github.com/punkpeye/awesome-mcp-servers"}
ENV_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
VALID_KINDS = {"mcp-server", "skill", "plugin", "extension", "rules", "cli-tool"}
VALID_WIN = {"supported", "remote", "requires-docker-or-wsl"}


def validate_resources(errors):
    rows = json.loads((ROOT / "resources.json").read_text(encoding="utf-8"))
    seen = {}
    for i, r in enumerate(rows):
        for k in ("name", "url", "kind", "category", "category_slug", "note"):
            if not r.get(k):
                errors.append(f"resources[{i}]: missing {k}")
        if not r["url"].startswith("https://"):
            errors.append(f'resources[{i}]: non-https URL {r["url"]}')
        if r["url"] in seen and r["url"] not in ALLOW_DUP:
            errors.append(f'duplicate URL {r["url"]} (rows {seen[r["url"]]} and {i})')
        seen[r["url"]] = i
        if not (ROOT / "categories" / f'{r["category_slug"]}.md').exists():
            errors.append(f'resources[{i}]: missing category file for {r["category_slug"]}')
    return len(rows)


def validate_installables_and_profiles(errors):
    inst_path = ROOT / "installables.json"
    prof_path = ROOT / "profiles.json"
    if not inst_path.exists() or not prof_path.exists():
        errors.append("missing installables.json or profiles.json")
        return 0, 0

    inst_doc = json.loads(inst_path.read_text(encoding="utf-8"))
    prof_doc = json.loads(prof_path.read_text(encoding="utf-8"))
    items = inst_doc.get("items", [])
    profiles = prof_doc.get("profiles", [])

    if inst_doc.get("count") != len(items):
        errors.append(f"installables.json count mismatch: {inst_doc.get('count')} != {len(items)}")
    if prof_doc.get("count") != len(profiles):
        errors.append(f"profiles.json count mismatch: {prof_doc.get('count')} != {len(profiles)}")

    seen_ids = set()
    for i, it in enumerate(items):
        iid = it.get("id", "")
        if not iid:
            errors.append(f"installables[{i}]: missing id")
        elif iid in seen_ids:
            errors.append(f"installables[{i}]: duplicate id {iid}")
        seen_ids.add(iid)

        if it.get("kind") not in VALID_KINDS:
            errors.append(f"installables[{iid}]: invalid kind {it.get('kind')}")
        if not str(it.get("url", "")).startswith("https://"):
            errors.append(f"installables[{iid}]: non-https url {it.get('url')}")
        if it.get("windows_x64") not in VALID_WIN:
            errors.append(f"installables[{iid}]: invalid windows_x64 {it.get('windows_x64')}")
        if not it.get("install"):
            errors.append(f"installables[{iid}]: missing install commands")
        for ev in it.get("env_vars", []):
            if not ENV_NAME_RE.match(ev):
                errors.append(f"installables[{iid}]: invalid env var name {ev}")

    seen_pids = set()
    buckets = ("mcps", "skills", "plugins", "extensions", "rules", "utilities")
    for i, prof in enumerate(profiles):
        pid = prof.get("id", "")
        if not pid:
            errors.append(f"profiles[{i}]: missing id")
        elif pid in seen_pids:
            errors.append(f"profiles[{i}]: duplicate id {pid}")
        seen_pids.add(pid)
        for b in buckets:
            for ref in prof.get(b, []):
                if ref not in seen_ids:
                    errors.append(f"profiles[{pid}].{b}: unknown installable id {ref}")

    return len(items), len(profiles)


def main():
    errors = []
    n_res = validate_resources(errors)
    n_inst, n_prof = validate_installables_and_profiles(errors)
    print(f"{n_res} resources, {n_inst} installables, {n_prof} profiles checked, {len(errors)} error(s)")
    for e in errors:
        print("ERROR:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
