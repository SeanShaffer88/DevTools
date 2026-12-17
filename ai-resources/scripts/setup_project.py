#!/usr/bin/env python3
"""Read-only project stack detector and AI resource recommender.

Inspects a project folder (without executing any project code) or accepts
explicit --stack / --need flags, then outputs the recommended MCP servers,
Agent Skills, Claude Code plugins, VS Code extensions, AI rules, and utilities
with Windows 11 x64 install commands and optional .mcp.json output.

Usage:
  python scripts/setup_project.py --project C:\\Projects\\MyApp
  python scripts/setup_project.py --project . --emit-mcp-json
  python scripts/setup_project.py --stack web-typescript-react --need database
  python scripts/setup_project.py --stack windows-dotnet-winui --client claude-code
  python scripts/setup_project.py --list-profiles
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "bin", "obj",
    "target", "dist", "build", ".next", ".nuxt", ".godot", ".gradle",
}
MANIFEST_READ_NAMES = {
    "package.json", "pyproject.toml", "requirements.txt", "Cargo.toml",
    "pubspec.yaml", "build.gradle", "build.gradle.kts", "CMakeLists.txt",
}


def load_data():
    installables_doc = json.loads((ROOT / "installables.json").read_text(encoding="utf-8"))
    profiles_doc = json.loads((ROOT / "profiles.json").read_text(encoding="utf-8"))
    by_id = {entry["id"]: entry for entry in installables_doc["items"]}
    return installables_doc["items"], by_id, profiles_doc["profiles"]


def scan_project(project_dir: Path, max_depth: int = 3):
    """Read-only bounded scan returning filenames, extensions, and manifest text."""
    names = set()
    rel_paths = set()
    extensions = set()
    text_chunks = []

    def walk(cur: Path, depth: int):
        if depth > max_depth:
            return
        try:
            entries = list(cur.iterdir())
        except OSError:
            return
        for entry in entries:
            if entry.is_dir():
                if entry.name in SKIP_DIRS:
                    continue
                if entry.name in {"prisma", "supabase", ".github"}:
                    rel_paths.add(entry.relative_to(project_dir).as_posix())
                walk(entry, depth + 1)
            elif entry.is_file():
                rel = entry.relative_to(project_dir).as_posix()
                names.add(entry.name)
                rel_paths.add(rel)
                if entry.suffix:
                    extensions.add(entry.suffix.lower())
                if entry.name in MANIFEST_READ_NAMES or entry.suffix.lower() in {".csproj", ".toc"}:
                    try:
                        text_chunks.append(entry.read_text(encoding="utf-8", errors="ignore")[:32768].lower())
                    except OSError:
                        pass

    walk(project_dir, 0)
    return names, rel_paths, extensions, "\n".join(text_chunks)


def detect_profiles(project_dir: Path, profiles):
    names, rel_paths, extensions, blob = scan_project(project_dir)
    matched = []
    reasons = {}
    for prof in profiles:
        if prof.get("always_include"):
            matched.append(prof["id"])
            reasons[prof["id"]] = ["baseline profile"]
            continue
        detect = prof.get("detect", {})
        hits = []
        for f in detect.get("files", []):
            if f in names or f in rel_paths:
                hits.append(f"file:{f}")
        for ext in detect.get("extensions", []):
            if ext.lower() in extensions:
                hits.append(f"ext:{ext}")
        for kw in detect.get("keywords", []):
            if kw.lower() in blob:
                hits.append(f"keyword:{kw}")
        if hits:
            matched.append(prof["id"])
            reasons[prof["id"]] = hits[:6]
    return matched, reasons


def collect_recommendations(profile_ids, needs, items, by_id, profiles, include_core=True):
    profile_map = {p["id"]: p for p in profiles}
    selected_profiles = []
    if include_core and "universal-core" not in profile_ids and "universal-core" in profile_map:
        selected_profiles.append(profile_map["universal-core"])
    for pid in profile_ids:
        if pid in profile_map and profile_map[pid] not in selected_profiles:
            selected_profiles.append(profile_map[pid])

    ordered_ids = []
    seen = set()
    buckets = ("mcps", "skills", "plugins", "extensions", "rules", "utilities")
    for prof in selected_profiles:
        for b in buckets:
            for item_id in prof.get(b, []):
                if item_id in by_id and item_id not in seen:
                    seen.add(item_id)
                    ordered_ids.append(item_id)

    need_set = {n.lower() for n in needs}
    if need_set:
        for entry in items:
            entry_tags = {t.lower() for t in entry.get("needs", []) + entry.get("stacks", [])}
            if need_set.intersection(entry_tags) and entry["id"] not in seen:
                seen.add(entry["id"])
                ordered_ids.append(entry["id"])

    return selected_profiles, [by_id[i] for i in ordered_ids]


def build_mcp_json(recommended, client="all"):
    servers = {}
    for entry in recommended:
        if entry["kind"] != "mcp-server":
            continue
        cfg = entry.get("install", {}).get("mcp_json")
        if cfg:
            key = entry["id"].removeprefix("mcp-")
            if entry["id"] == "mcp-devtools-local":
                cfg = {
                    "command": sys.executable,
                    "args": [str(ROOT / "local-mcps" / "devtools_mcp_server.py")],
                }
            servers[key] = cfg
    top_key = "servers" if client == "vscode" else "mcpServers"
    return {top_key: servers}


def format_text(selected_profiles, recommended, reasons, client):
    lines = ["=== DevTools AI Resource Setup Plan (Windows 11 x64) ===", ""]
    lines.append("Matched profiles:")
    for p in selected_profiles:
        why = f" ({', '.join(reasons[p['id']])})" if p["id"] in reasons else ""
        lines.append(f"  - {p['id']}: {p['title']}{why}")
    lines.append("")

    by_kind = {}
    for entry in recommended:
        by_kind.setdefault(entry["kind"], []).append(entry)

    order = [
        ("mcp-server", "MCP Servers"),
        ("skill", "Agent Skills (SKILL.md)"),
        ("plugin", "Claude Code Plugins"),
        ("extension", "VS Code / Cursor Extensions"),
        ("rules", "AI Rules & Spec Frameworks"),
        ("cli-tool", "AI Dev Utilities"),
    ]
    for kind, heading in order:
        group = by_kind.get(kind, [])
        if not group:
            continue
        lines.append(f"## {heading} ({len(group)})")
        for entry in group:
            env = f" [env: {', '.join(entry['env_vars'])}]" if entry.get("env_vars") else ""
            lines.append(f"  * {entry['name']} ({entry['id']}){env}")
            lines.append(f"    {entry['description']}")
            inst = entry.get("install", {})
            if client == "claude-code" and inst.get("claude_code"):
                lines.append(f"    cmd: {inst['claude_code']}")
            elif client == "vscode" and inst.get("vscode"):
                lines.append(f"    cmd: {inst['vscode']}")
            else:
                for k in ("claude_code", "skills_cli", "vscode", "shell"):
                    if inst.get(k):
                        lines.append(f"    {k}: {inst[k]}")
            if inst.get("source_path"):
                lines.append(f"    copy from DevTools: {inst['source_path']}")
        lines.append("")

    notes = [p["windows_notes"] for p in selected_profiles if p.get("windows_notes")]
    if notes:
        lines.append("## Windows 11 x64 notes")
        for n in notes:
            lines.append(f"  - {n}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Detect project stack and recommend installable AI resources.")
    parser.add_argument("--project", type=Path, help="Path to target project folder (read-only scan).")
    parser.add_argument("--stack", action="append", default=[], help="Profile ID to include (repeatable).")
    parser.add_argument("--need", action="append", default=[], help="Capability tag to add (repeatable, e.g. database, security, browser-testing).")
    parser.add_argument("--no-core", action="store_true", help="Exclude universal-core baseline profile.")
    parser.add_argument("--client", choices=["all", "claude-code", "cursor", "vscode", "codex", "windsurf", "cline"], default="all")
    parser.add_argument("--emit-mcp-json", action="store_true", help="Print a ready-to-save .mcp.json for matched MCP servers.")
    parser.add_argument("--json", action="store_true", help="Output full machine-readable JSON plan.")
    parser.add_argument("--list-profiles", action="store_true", help="List available stack profiles.")
    parser.add_argument("--list-installables", action="store_true", help="List all installable item IDs and kinds.")
    args = parser.parse_args(argv)

    items, by_id, profiles = load_data()

    if args.list_profiles:
        for p in profiles:
            print(f"{p['id']:28s} {p['title']}")
        return 0

    if args.list_installables:
        for it in items:
            print(f"{it['id']:34s} {it['kind']:12s} {it['name']}")
        return 0

    profile_ids = list(args.stack)
    reasons = {}
    if args.project:
        if not args.project.is_dir():
            print(f"ERROR: project directory not found: {args.project}", file=sys.stderr)
            return 1
        detected, reasons = detect_profiles(args.project, profiles)
        for pid in detected:
            if pid not in profile_ids:
                profile_ids.append(pid)

    known_ids = {p["id"] for p in profiles}
    unknown = [pid for pid in profile_ids if pid not in known_ids]
    if unknown:
        print(f"ERROR: unknown stack profile(s): {', '.join(unknown)}. Use --list-profiles.", file=sys.stderr)
        return 1

    if not profile_ids and not args.need:
        profile_ids = ["universal-core"]

    selected_profiles, recommended = collect_recommendations(
        profile_ids, args.need, items, by_id, profiles, include_core=not args.no_core
    )

    if args.emit_mcp_json:
        print(json.dumps(build_mcp_json(recommended, client=args.client), indent=2))
        return 0

    if args.json:
        out = {
            "platformTarget": "Windows 11 x64",
            "profiles": [p["id"] for p in selected_profiles],
            "reasons": reasons,
            "recommended": recommended,
            "mcpJson": build_mcp_json(recommended, client=args.client),
        }
        print(json.dumps(out, indent=2))
        return 0

    print(format_text(selected_profiles, recommended, reasons, args.client))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
