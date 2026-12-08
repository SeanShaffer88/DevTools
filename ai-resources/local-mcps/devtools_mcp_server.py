#!/usr/bin/env python3
"""Zero-dependency local MCP stdio server for SeanShaffer88/DevTools.

Exposes read-only offline tools so any MCP client (Claude Code, VS Code,
Cursor, Windsurf, Cline, Codex) on Windows 11 x64 can query DevTools'
knowledge domains, AI resource catalog, first-party local skills, and
project stack auto-setup planner without external packages or network calls.

Protocol: Model Context Protocol (JSON-RPC 2.0 over stdio, newline-delimited).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
AI_RESOURCES = HERE.parent
REPO_ROOT = AI_RESOURCES.parent
SETUP_SCRIPT = AI_RESOURCES / "scripts" / "setup_project.py"
LOCAL_SKILLS_DIR = AI_RESOURCES / "local-skills"
LOCAL_RULES_DIR = AI_RESOURCES / "local-rules"

SERVER_INFO = {
    "name": "devtools-local",
    "version": "0.7.1",
}
PROTOCOL_VERSION = "2024-11-05"


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def tool_list_domains(_args: dict[str, Any]) -> dict[str, Any]:
    manifest = _load_json(REPO_ROOT / "manifest.json")
    domains = [
        {
            "id": d.get("id"),
            "title": d.get("title"),
            "folder": d.get("folder"),
            "manifest": d.get("manifest"),
            "bundle": d.get("bundle"),
            "covers": d.get("covers"),
            "files": d.get("files"),
        }
        for d in manifest.get("domains", [])
    ]
    return {"count": len(domains), "domains": domains}


def tool_search_ai_resources(args: dict[str, Any]) -> dict[str, Any]:
    query = str(args.get("query", "")).strip().lower()
    kind_filter = str(args.get("kind", "")).strip().lower()
    limit = max(1, min(int(args.get("limit", 20)), 100))
    terms = [t for t in re.split(r"\s+", query) if t]

    installables = _load_json(AI_RESOURCES / "installables.json").get("items", [])
    resource_doc = _load_json(AI_RESOURCES / "resources.json")
    resources = resource_doc if isinstance(resource_doc, list) else resource_doc.get("entries", [])

    matched_installables = []
    for item in installables:
        if kind_filter and item.get("kind", "").lower() != kind_filter:
            continue
        blob = " ".join(
            [
                str(item.get("id", "")),
                str(item.get("name", "")),
                str(item.get("kind", "")),
                str(item.get("note", "")),
                " ".join(item.get("tags", [])),
            ]
        ).lower()
        if all(t in blob for t in terms):
            matched_installables.append(
                {
                    "id": item.get("id"),
                    "name": item.get("name"),
                    "kind": item.get("kind"),
                    "url": item.get("url"),
                    "note": item.get("note"),
                    "tags": item.get("tags", []),
                    "install": item.get("install", {}),
                }
            )
            if len(matched_installables) >= limit:
                break

    matched_resources = []
    for entry in resources:
        if kind_filter and entry.get("kind", "").lower() != kind_filter:
            continue
        blob = " ".join(
            [
                str(entry.get("name", "")),
                str(entry.get("category", "")),
                str(entry.get("kind", "")),
                str(entry.get("note", "")),
            ]
        ).lower()
        if all(t in blob for t in terms):
            matched_resources.append(
                {
                    "name": entry.get("name"),
                    "category": entry.get("category"),
                    "kind": entry.get("kind"),
                    "url": entry.get("url"),
                    "note": entry.get("note"),
                }
            )
            if len(matched_resources) >= limit:
                break

    return {
        "query": query,
        "installables_count": len(matched_installables),
        "installables": matched_installables,
        "resources_count": len(matched_resources),
        "resources": matched_resources,
    }


def tool_plan_project_setup(args: dict[str, Any]) -> dict[str, Any]:
    cmd = [sys.executable, str(SETUP_SCRIPT), "--json"]
    project_path = args.get("project_path")
    if project_path:
        cmd.extend(["--project", str(project_path)])
    for stack in args.get("stacks") or []:
        cmd.extend(["--stack", str(stack)])
    for need in args.get("needs") or []:
        cmd.extend(["--need", str(need)])
    client = str(args.get("client") or "all")
    cmd.extend(["--client", client])

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"setup_project.py exited {proc.returncode}")
    data = json.loads(proc.stdout)
    if client == "vscode" and "mcpJson" in data and "mcpServers" in data["mcpJson"]:
        data["mcpJson"] = {"servers": data["mcpJson"]["mcpServers"]}
    return data


def tool_search_devtools_knowledge(args: dict[str, Any]) -> dict[str, Any]:
    query = str(args.get("query", "")).strip().lower()
    domain = str(args.get("domain", "")).strip().lower()
    limit = max(1, min(int(args.get("limit", 15)), 50))
    terms = [t for t in re.split(r"\s+", query) if t]

    manifest = _load_json(REPO_ROOT / "manifest.json")
    matches = []
    for entry in manifest.get("files", []):
        if not isinstance(entry, dict):
            continue
        rel = str(entry.get("path", ""))
        summary = str(entry.get("summary", ""))
        if domain and not rel.lower().startswith(domain + "/"):
            continue
        blob = f"{rel} {summary}".lower()
        if all(t in blob for t in terms):
            matches.append({"path": rel, "summary": summary, "bytes": entry.get("bytes")})
            if len(matches) >= limit:
                break
    return {"query": query, "domain": domain or None, "count": len(matches), "matches": matches}


def tool_list_local_resources(_args: dict[str, Any]) -> dict[str, Any]:
    skills = []
    if LOCAL_SKILLS_DIR.is_dir():
        for d in sorted(LOCAL_SKILLS_DIR.iterdir()):
            skill_md = d / "SKILL.md"
            if d.is_dir() and skill_md.is_file():
                skills.append({"id": d.name, "path": f"ai-resources/local-skills/{d.name}/SKILL.md"})
    rules = []
    if LOCAL_RULES_DIR.is_dir():
        for f in sorted(LOCAL_RULES_DIR.glob("*.md")):
            rules.append({"id": f.stem, "path": f"ai-resources/local-rules/{f.name}"})
    return {"skills": skills, "rules": rules}


def tool_read_local_resource(args: dict[str, Any]) -> dict[str, Any]:
    kind = str(args.get("kind", "skill")).strip().lower()
    name = str(args.get("name", "")).strip()
    if not name or "/" in name or "\\" in name or ".." in name:
        raise ValueError("Invalid resource name")
    if kind == "skill":
        target = LOCAL_SKILLS_DIR / name / "SKILL.md"
    elif kind == "rule":
        fname = name if name.endswith(".md") else f"{name}.md"
        target = LOCAL_RULES_DIR / fname
    else:
        raise ValueError("kind must be 'skill' or 'rule'")
    if not target.is_file():
        raise FileNotFoundError(f"Resource not found: {target.relative_to(REPO_ROOT)}")
    return {
        "kind": kind,
        "name": name,
        "path": str(target.relative_to(REPO_ROOT)).replace("\\", "/"),
        "content": target.read_text(encoding="utf-8"),
    }


TOOLS = [
    {
        "name": "list_domains",
        "description": "List all DevTools knowledge domains with their manifests and single-file AI bundles.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "search_ai_resources",
        "description": "Search DevTools' 375 AI resources and 120 Windows 11 x64 installables (MCP servers, Agent Skills, plugins, extensions, rules, utilities).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search terms (space-separated, case-insensitive)."},
                "kind": {"type": "string", "description": "Optional kind filter (e.g. mcp-server, agent-skill, claude-plugin, ide-extension, rule-tool, utility)."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "plan_project_setup",
        "description": "Read-only stack detection and AI setup planner (MCP servers, skills, plugins, rules, and client-specific mcp.json) for a project on Windows 11 x64.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_path": {"type": "string", "description": "Optional local project directory to inspect read-only."},
                "stacks": {"type": "array", "items": {"type": "string"}, "description": "Optional explicit stack profile IDs."},
                "needs": {"type": "array", "items": {"type": "string"}, "description": "Optional capability keywords (e.g. godot, postgres, security, wow)."},
                "client": {"type": "string", "enum": ["all", "claude-code", "vscode", "cursor", "windsurf", "codex", "cline"], "default": "all"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "search_devtools_knowledge",
        "description": "Search indexed files and summaries across all DevTools knowledge domains offline.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search terms."},
                "domain": {"type": "string", "description": "Optional domain folder filter (e.g. godot, wow-addons, kotlin, portableapps, knowledge, ai-resources)."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 15},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_local_resources",
        "description": "List first-party offline Agent Skills (SKILL.md) and drop-in AGENTS.md rule templates bundled in DevTools.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "read_local_resource",
        "description": "Read the full Markdown content of a bundled first-party Agent Skill or AGENTS.md rule template.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string", "enum": ["skill", "rule"], "default": "skill"},
                "name": {"type": "string", "description": "Skill folder ID (e.g. godot-gamedev) or rule filename stem (e.g. AGENTS.godot-gamedev)."},
            },
            "required": ["name"],
            "additionalProperties": False,
        },
    },
]

HANDLERS = {
    "list_domains": tool_list_domains,
    "search_ai_resources": tool_search_ai_resources,
    "plan_project_setup": tool_plan_project_setup,
    "search_devtools_knowledge": tool_search_devtools_knowledge,
    "list_local_resources": tool_list_local_resources,
    "read_local_resource": tool_read_local_resource,
}


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        fn = HANDLERS.get(name)
        if not fn:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
        try:
            payload = fn(arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=False)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
