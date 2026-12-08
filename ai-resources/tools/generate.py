#!/usr/bin/env python3
"""Generate categories/*.md, resources.json, resources.csv, llms.txt, and
manifest.json from tools/catalog.py + tools/catalog2.py + tools/catalog_installables.py.
Run: python3 tools/generate.py"""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from catalog import CATEGORIES
from catalog2 import CATEGORIES2
from catalog_installables import MCP_EXTRA_ENTRIES, CATEGORIES3

ROOT = Path(__file__).resolve().parent.parent


def build_categories():
    merged = []
    for slug, title, intro, entries in CATEGORIES + CATEGORIES2:
        if slug == "mcp-servers":
            seen_urls = {u for _, u, _, _ in entries}
            combined = list(entries)
            for entry in MCP_EXTRA_ENTRIES:
                if entry[1] not in seen_urls:
                    combined.append(entry)
                    seen_urls.add(entry[1])
            merged.append((slug, title, intro, combined))
        else:
            merged.append((slug, title, intro, list(entries)))
    for slug, title, intro, entries in CATEGORIES3:
        merged.append((slug, title, intro, list(entries)))
    return merged


def _summarize_md(path: Path) -> str:
    if path.suffix != ".md":
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def update_manifest():
    manifest_path = ROOT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["generated"] = "2026-12-07"
    manifest["purpose"] = (
        "AI development resource & auto-setup index: MCP servers, agent skills (SKILL.md), "
        "IDE/CLI plugins and extensions, AI rules/specs, stack auto-setup profiles, toolchains, "
        "agent frameworks, local inference, models/providers, RAG, eval, coding agents, and ML libraries."
    )
    manifest["startHere"] = [
        "AGENTS.md",
        "README.md",
        "llms.txt",
        "playbooks/auto-setup-for-project.md",
    ]
    files = []
    skip_dirs = {"__pycache__", ".git"}
    for p in sorted(ROOT.rglob("*"), key=lambda x: x.relative_to(ROOT).as_posix()):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if skip_dirs.intersection(rel.parts) or rel.as_posix() == "manifest.json":
            continue
        files.append({
            "path": rel.as_posix(),
            "bytes": p.stat().st_size,
            "summary": _summarize_md(p),
        })
    manifest["files"] = files
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main():
    all_cats = build_categories()
    rows, total = [], 0
    index_lines = []
    for slug, title, intro, entries in all_cats:
        total += len(entries)
        body = [f"# {title}", "", intro, "", f"**{len(entries)} resources.**", ""]
        for name, url, kind, note in entries:
            body.append(f"- **[{name}]({url})** — _{kind}._ {note}")
            rows.append({"name": name, "url": url, "kind": kind,
                         "category": title, "category_slug": slug, "note": note})
        body.append("")
        body.append("_Part of [AI Knowledge Vault](../README.md). Verify every resource at its primary source before relying on it._")
        (ROOT / "categories" / f"{slug}.md").write_text("\n".join(body) + "\n", encoding="utf-8", newline="\n")
        index_lines.append(f"- [{title}](categories/{slug}.md) ({len(entries)})")
    (ROOT / "resources.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    with open(ROOT / "resources.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["name","url","kind","category","category_slug","note"])
        w.writeheader(); w.writerows(rows)
    llms = [
        "# AI Knowledge Vault & Project Auto-Setup Hub",
        "",
        "> Curated, AI-readable index of MCP servers, Agent Skills (SKILL.md), IDE/CLI plugins and extensions, AI rules, toolchains, agent frameworks, local inference, RAG, evaluation, and learning resources — plus machine-readable Windows 11 x64 install commands and stack profiles.",
        "",
        f"{total} resources in {len(all_cats)} categories.",
        "",
        "## Start here",
        "",
        "- [README](README.md): what this is, point-your-AI prompt, and quickstart",
        "- [AGENTS](AGENTS.md): instructions for an AI consuming this vault",
        "- [Auto-setup playbook](playbooks/auto-setup-for-project.md): detect project stack and install needed MCPs, skills, plugins, and rules",
        "",
        "## Actionable install catalogs (Windows 11 x64)",
        "",
        "- [installables.json](installables.json): structured install commands, `.mcp.json` blocks, env var names, and stack tags",
        "- [profiles.json](profiles.json): 12 project-stack bundles mapping project files to MCPs, skills, plugins, extensions, and rules",
        "- [scripts/setup_project.py](scripts/setup_project.py): zero-dependency CLI to detect a project's stack and emit install commands or `.mcp.json`",
        "- [scripts/Install-AiProjectStack.ps1](scripts/Install-AiProjectStack.ps1): Windows 11 x64 PowerShell 7 one-shot installer (dry-run by default; `-Apply -WriteMcpJson` to install)",
        "",
        "## Categories",
        "",
    ] + index_lines + [
        "",
        "## Machine-readable",
        "",
        "- [resources.json](resources.json)",
        "- [resources.csv](resources.csv)",
        "- [installables.json](installables.json)",
        "- [profiles.json](profiles.json)",
    ]
    (ROOT / "llms.txt").write_text("\n".join(llms) + "\n", encoding="utf-8", newline="\n")
    update_manifest()
    print(f"{total} entries, {len(all_cats)} categories, {len({r['url'] for r in rows})} distinct URLs")


if __name__ == "__main__":
    main()
