"""Audit Godot AnimationPlayer tracks, root nodes, and requested animation names statically.

Read-only. Resolves each animation track's NodePath against the scene (including
instanced scenes), flags Godot 3->4 renamed properties, missing root nodes,
method tracks whose target script lacks the method, duplicate tracks, autoplay
names, and literal play()/queue()/has_animation() calls in scene scripts that
name an animation no player in the scene provides.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

from .agent_reports import AgentArgumentParser, agent_error, text_report
from .common import emit, finding, read_text, result
from .godot_project import (decode_value, parse_ext_resources, parse_sections, project_root,
                            relpath, resolve_res, section_properties, walk_project)
from .autoload_signal_graph_validator import normalize_node_path
from .collision_layer_auditor import collect_scene

# Documented Godot 3 -> 4 property renames that silently break old track paths.
LEGACY_PROPERTIES = {
    "rect_position": "position", "rect_scale": "scale", "rect_rotation": "rotation",
    "rect_size": "size", "rect_min_size": "custom_minimum_size",
    "rect_pivot_offset": "pivot_offset", "rect_clip_content": "clip_contents",
    "hint_tooltip": "tooltip_text", "margin_left": "offset_left", "margin_top": "offset_top",
    "margin_right": "offset_right", "margin_bottom": "offset_bottom",
    "bbcode_text": "text", "percent_visible": "visible_ratio",
}
# Common engine methods a method track may call; not defined in the node's script.
BUILTIN_METHODS = {
    "queue_free", "free", "hide", "show", "set_visible", "play", "stop", "pause",
    "queue_redraw", "set_process", "set_physics_process", "emit_signal", "call_deferred",
    "set_deferred", "look_at", "update", "set_current_animation", "set_speed_scale",
    "advance", "seek", "set_blend_position", "set", "get", "call",
}
METHOD_FUNC_RE = re.compile(r"^\s*func\s+([A-Za-z_]\w*)\s*\(", re.M)
_ANIM_METHODS = "play|play_backwards|queue|has_animation|get_animation|set_current_animation"
# Animation-name calls with an explicit receiver we can resolve to a scene node.
PLAY_RECEIVER_RE = re.compile(
    r'(?P<recv>\$"(?:\\.|[^"\\])*"|\$[A-Za-z0-9_./%]+|%[A-Za-z0-9_./]+'
    r'|get_node(?:_or_null)?\s*\(\s*"(?:\\.|[^"\\])*"\s*\)|self)'
    r'\s*\.\s*(?P<method>' + _ANIM_METHODS + r')\s*\(\s*&?(?P<name>"(?:\\.|[^"\\])*")')
# Bare self-calls (e.g. a script that extends AnimationPlayer); not dot-prefixed.
PLAY_BARE_RE = re.compile(
    r'(?<![.\w])(?P<method>' + _ANIM_METHODS + r')\s*\(\s*&?(?P<name>"(?:\\.|[^"\\])*")')
LIB_ENTRY_RE = re.compile(r'"((?:\\.|[^"\\])*)"\s*:\s*(SubResource|ExtResource)\(\s*"([^"]+)"\s*\)')
DATA_BLOCK_RE = re.compile(r"_data\s*=\s*\{([^}]*)\}", re.S)
RESOURCE_REF_RE = re.compile(r'(SubResource|ExtResource)\(\s*"([^"]+)"\s*\)')
TRACK_TYPE_RE = re.compile(r'tracks/(\d+)/type\s*=\s*"([^"]+)"')
METHOD_NAME_RE = re.compile(r'"method"\s*:\s*&?"((?:\\.|[^"\\])*)"')


def _string(raw: str) -> str:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw[1:-1]


def _balanced_block(text: str, start: int) -> str:
    """Content between the first '{' at/after start and its matching '}'."""
    open_index = text.find("{", start)
    if open_index < 0:
        return ""
    depth = 0
    in_string = False
    escaped = False
    for index in range(open_index, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[open_index + 1:index]
    return ""


def parse_tracks(text: str) -> list[dict]:
    tracks = []
    for match in TRACK_TYPE_RE.finditer(text):
        index = match.group(1)
        track_type = match.group(2)
        path_match = re.search(rf'tracks/{index}/path\s*=\s*NodePath\("((?:\\.|[^"\\])*)"\)', text)
        target = _string('"' + path_match.group(1) + '"') if path_match else ""
        methods: list[str] = []
        if track_type == "method":
            keys_match = re.search(rf"tracks/{index}/keys\s*=\s*\{{", text)
            if keys_match:
                block = _balanced_block(text, keys_match.start())
                methods = [_string('"' + m + '"') for m in METHOD_NAME_RE.findall(block)]
        tracks.append({"index": int(index), "type": track_type, "target": target, "methods": methods})
    return tracks


def _local_nodes(sections: list[dict]) -> list[dict]:
    """Local (non-instanced) node rows with path, type, props, script id, unique flag."""
    nodes = []
    seen_root = False
    for section in sections:
        if section["kind"] != "node":
            continue
        attrs = section["attrs"]
        name = str(decode_value(attrs.get("name", '""')))
        parent = str(decode_value(attrs.get("parent", '"."')))
        is_root = not seen_root and parent in {"", "."}
        seen_root = True
        if is_root:
            path = "."
        elif parent in {"", "."}:
            path = name
        else:
            normalized = normalize_node_path(".", parent)
            path = name if normalized == "." else normalized + "/" + name
        script_id = None
        script_match = re.search(r'ExtResource\(\s*"([^"]+)"\s*\)', attrs.get("script", ""))
        if script_match:
            script_id = script_match.group(1)
        nodes.append({"path": path, "name": name,
                      "type": str(decode_value(attrs.get("type", '""'))),
                      "props": section_properties(section), "scriptId": script_id,
                      "instanced": "instance" in attrs})
    return nodes


class _Resources:
    """Resolves inline sub-resources and external .tres resources for one scene."""

    def __init__(self, root: Path, ext: dict[str, str], subs: dict[str, dict], path: Path):
        self.root = root
        self.ext = ext
        self.subs = subs
        self.path = path
        self.cache: dict[str, tuple] = {}

    def resolve(self, kind: str, rid: str, depth: int = 0) -> tuple | None:
        """Return (type, text, ext, subs, path) for a resource reference, or None."""
        if depth > 8:
            return None
        if kind == "SubResource":
            section = self.subs.get(rid)
            if section is None:
                return None
            rtype = str(decode_value(section["attrs"].get("type", '""')))
            return (rtype, section.get("body", ""), self.ext, self.subs, self.path)
        path_str = self.ext.get(rid)
        if not path_str:
            return None
        try:
            res_path = resolve_res(self.root, str(decode_value(path_str)), must_exist=True)
            key = str(res_path)
            if key in self.cache:
                return self.cache[key]
            text = read_text(res_path)
            sections = parse_sections(text)
            rtype = ""
            for section in sections:
                if section["kind"] == "gd_resource":
                    rtype = str(decode_value(section["attrs"].get("type", '""')))
                    break
            new_ext = parse_ext_resources(text)
            new_subs = {str(decode_value(s["attrs"].get("id", '""'))): s
                        for s in sections if s["kind"] == "sub_resource"}
            result = (rtype, text, new_ext, new_subs, res_path)
            self.cache[key] = result
            return result
        except (OSError, ValueError):
            return None


def _library_animations(resources: _Resources, kind: str, rid: str) -> list[tuple[str, str]]:
    """Return [(animation name, animation resource text)] for a library reference."""
    resolved = resources.resolve(kind, rid)
    if resolved is None:
        return []
    rtype, text, next_ext, next_subs, next_path = resolved
    nested = _Resources(resources.root, next_ext, next_subs, next_path)
    animations: list[tuple[str, str]] = []
    if rtype == "AnimationLibrary":
        data_match = DATA_BLOCK_RE.search(text)
        if data_match:
            for name_match in LIB_ENTRY_RE.finditer(data_match.group(1)):
                anim_name = _string('"' + name_match.group(1) + '"')
                anim = nested.resolve(name_match.group(2), name_match.group(3))
                if anim and anim[0] == "Animation":
                    animations.append((anim_name, anim[1]))
    elif rtype == "Animation":
        name_match = re.search(r'resource_name\s*=\s*"((?:\\.|[^"\\])*)"', text)
        animations.append((_string('"' + name_match.group(1) + '"') if name_match else "", text))
    return animations


def _resolve_target(player_path: str, root_node: str, node_part: str,
                    expanded: dict, unique: dict) -> tuple[str | None, str | None]:
    """Return (resolved path, error). error is set when the path cannot resolve."""
    try:
        root_path = normalize_node_path(player_path, root_node)
    except ValueError as exc:
        return None, f"root_node {root_node!r}: {exc}"
    if not node_part:
        return root_path, None
    segments = node_part.split("/")
    if segments[0].startswith("%"):
        uname = segments[0][1:]
        if uname not in unique:
            return None, f"unique node %{uname} not found in scene"
        base = unique[uname]
        rest = "/".join(segments[1:])
        if any(seg.startswith("%") for seg in segments[1:]):
            return None, "mid-path unique names are not resolved statically"
        try:
            return (normalize_node_path(base, rest) if rest else base), None
        except ValueError as exc:
            return None, str(exc)
    if any(seg.startswith("%") for seg in segments):
        return None, "mid-path unique names are not resolved statically"
    try:
        return normalize_node_path(root_path, node_part), None
    except ValueError as exc:
        return None, str(exc)


def _resolve_receiver(recv: str, node_path: str, unique: dict) -> str | None:
    """Resolve a call receiver ($Node, %Unique, get_node, self) to a scene node path."""
    if recv == "self":
        return node_path
    if recv.startswith("$"):
        target = recv[1:].strip()
        if target.startswith('"'):
            target = _string(target)
        try:
            return normalize_node_path(node_path, target)
        except ValueError:
            return None
    if recv.startswith("%"):
        return unique.get(recv[1:])
    if recv.startswith("get_node"):
        match = re.search(r'"((?:\\.|[^"\\])*)"', recv)
        if match:
            try:
                return normalize_node_path(node_path, _string('"' + match.group(1) + '"'))
            except ValueError:
                return None
    return None


def audit_scene(root: Path, scene: Path, findings: list[dict]) -> dict:
    scene_rel = relpath(root, scene)
    text = read_text(scene)
    sections = parse_sections(text)
    ext = parse_ext_resources(text)
    subs = {str(decode_value(s["attrs"].get("id", '""'))): s
            for s in sections if s["kind"] == "sub_resource"}
    resources = _Resources(root, ext, subs, scene)
    local_nodes = _local_nodes(sections)
    try:
        expanded, _ = collect_scene(root, scene, resolve_scripts=True)
    except (OSError, ValueError, RecursionError) as exc:
        findings.append(finding("SceneGraphError", scene_rel, "error", str(exc)))
        expanded = {}
    unique = {}
    for path, record in expanded.items():
        if record.get("props", {}).get("unique_name_in_owner") is True:
            unique[path.split("/")[-1]] = path

    players = []
    player_names: dict[str, set[str]] = {}
    for node in local_nodes:
        if node["type"] != "AnimationPlayer" or node["instanced"]:
            continue
        props = node["props"]
        root_node = props.get("root_node", "..")
        root_node = root_node if isinstance(root_node, str) else ".."
        libraries_raw = props.get("libraries", "")
        animations: dict[str, str] = {}
        if isinstance(libraries_raw, str) and libraries_raw.strip():
            for lib_match in LIB_ENTRY_RE.finditer(libraries_raw):
                lib_name = _string('"' + lib_match.group(1) + '"')
                resolved_lib = resources.resolve(lib_match.group(2), lib_match.group(3))
                if resolved_lib is None:
                    findings.append(finding("AnimationLibraryMissing", scene_rel, "error",
                                            f"AnimationPlayer {node['path']!r} library {lib_name!r} reference "
                                            f"{lib_match.group(2)}({lib_match.group(3)}) could not be resolved",
                                            nodePath=node["path"], library=lib_name))
                    continue
                for anim_name, anim_text in _library_animations(resources, lib_match.group(2), lib_match.group(3)):
                    qualified = anim_name if not lib_name else f"{lib_name}/{anim_name}"
                    animations[qualified] = anim_text
        root_path, root_error = _resolve_target(node["path"], root_node, "", expanded, unique)
        if root_error or root_path not in expanded:
            findings.append(finding("RootNodeMissing", scene_rel, "error",
                                    f"AnimationPlayer {node['path']!r} root_node {root_node!r} does not resolve"
                                    + (f": {root_error}" if root_error else ""),
                                    nodePath=node["path"], rootNode=root_node))
        names_set = set(animations)
        for qualified in animations:
            names_set.add(qualified.split("/", 1)[-1])
        player_names[node["path"]] = names_set
        autoplay = props.get("autoplay", "")
        if isinstance(autoplay, str) and autoplay and autoplay not in names_set:
            findings.append(finding("AutoplayMissing", scene_rel, "error",
                                    f"AnimationPlayer {node['path']!r} autoplay {autoplay!r} is not an animation "
                                    "in its libraries", nodePath=node["path"], animation=autoplay))
        track_count = 0
        for anim_name, anim_text in sorted(animations.items()):
            seen_tracks: dict[tuple[str, str], int] = {}
            for track in parse_tracks(anim_text):
                track_count += 1
                node_part, _, property_part = track["target"].partition(":")
                property_head = property_part.split(":")[0] if property_part else ""
                # Method tracks on the same node may call different methods; only
                # value/transform/bezier tracks animating one property conflict.
                if track["type"] != "method":
                    signature = (track["type"], track["target"])
                    if signature in seen_tracks:
                        findings.append(finding("DuplicateTrack", scene_rel, "warning",
                                                f"animation {anim_name!r} has duplicate {track['type']} track "
                                                f"{track['target']!r} (tracks {seen_tracks[signature]} and {track['index']})",
                                                nodePath=node["path"], animation=anim_name, track=track["index"]))
                    else:
                        seen_tracks[signature] = track["index"]
                target, error = _resolve_target(node["path"], root_node, node_part, expanded, unique)
                if error or target not in expanded:
                    findings.append(finding("TrackNodeMissing", scene_rel, "error",
                                            f"animation {anim_name!r} track {track['index']} path "
                                            f"{track['target']!r} does not resolve to a node"
                                            + (f": {error}" if error else ""),
                                            nodePath=node["path"], animation=anim_name,
                                            track=track["index"], target=track["target"]))
                    continue
                if property_head in LEGACY_PROPERTIES:
                    findings.append(finding("TrackPropertyLegacy", scene_rel, "error",
                                            f"animation {anim_name!r} track {track['index']} uses Godot 3 property "
                                            f"{property_head!r}; Godot 4 renamed it to {LEGACY_PROPERTIES[property_head]!r}",
                                            nodePath=node["path"], animation=anim_name, track=track["index"],
                                            property=property_head,
                                            replacement=LEGACY_PROPERTIES[property_head]))
                if track["type"] == "method":
                    script_rel = expanded[target].get("script")
                    if script_rel:
                        try:
                            script_text = read_text(root / script_rel)
                            defined = set(METHOD_FUNC_RE.findall(script_text))
                        except OSError:
                            defined = set()
                        for method in track["methods"]:
                            if method not in defined and method not in BUILTIN_METHODS:
                                findings.append(finding("MethodTrackMissing", scene_rel, "warning",
                                                        f"animation {anim_name!r} track {track['index']} calls method "
                                                        f"{method!r} on {target!r}, not found in {script_rel}",
                                                        nodePath=node["path"], animation=anim_name,
                                                        track=track["index"], method=method, script=script_rel))
        players.append({"nodePath": node["path"], "rootNode": root_node,
                        "animations": sorted(animations), "trackCount": track_count})

    if players:
        for node in local_nodes:
            if not node["scriptId"]:
                continue
            script_path_str = ext.get(node["scriptId"])
            if not script_path_str:
                continue
            try:
                script_path = resolve_res(root, str(decode_value(script_path_str)), must_exist=True)
                script_text = read_text(script_path)
            except (OSError, ValueError):
                continue
            # Resolve each call's receiver; only check calls that target a known
            # AnimationPlayer node. Bare calls are self-calls (the script's node).
            calls: list[tuple[str | None, str]] = []
            for match in PLAY_RECEIVER_RE.finditer(script_text):
                calls.append((_resolve_receiver(match.group("recv"), node["path"], unique),
                              _string(match.group("name"))))
            for match in PLAY_BARE_RE.finditer(script_text):
                calls.append((node["path"], _string(match.group("name"))))
            for recv_path, name in calls:
                if not name or recv_path is None:
                    continue
                names = player_names.get(recv_path)
                if names is None:
                    continue  # receiver is not a known AnimationPlayer (e.g. AnimatedSprite2D)
                if name not in names:
                    findings.append(finding("ScriptAnimationMissing", relpath(root, script_path), "error",
                                            f"script requests animation {name!r} but AnimationPlayer "
                                            f"{recv_path!r} in {scene_rel} does not provide it",
                                            scene=scene_rel, nodePath=node["path"],
                                            playerNode=recv_path, animation=name))
    return {"scene": scene_rel, "players": players}


def audit(root: Path, scenes: list[str], max_files: int) -> dict:
    findings: list[dict] = []
    files = walk_project(root, {".tscn"}, max_files=max_files)
    if scenes:
        scene_paths = [resolve_res(root, value if value.startswith("res://") else "res://" + value,
                                   must_exist=True) for value in scenes]
    else:
        scene_paths = files
    records = []
    for scene in sorted(set(scene_paths)):
        try:
            records.append(audit_scene(root, scene, findings))
        except (OSError, ValueError, RecursionError) as exc:
            findings.append(finding("SceneGraphError", relpath(root, scene), "error", str(exc)))
    if not any(record["players"] for record in records):
        findings.append(finding("NoAnimationPlayers", str(root), "info",
                                "no AnimationPlayer nodes were found in the scanned scenes"))
    return {"findings": findings, "scenes": records}


def main(argv=None):
    parser = AgentArgumentParser(description=__doc__, report_tool="AnimationTrackAuditor")
    parser.add_argument("project", type=Path)
    parser.add_argument("--scene", action="append", default=[],
                        help="limit to these .tscn res:// paths; repeatable (default: all scenes)")
    parser.add_argument("--max-files", type=int, default=20_000)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="emit standard agent JSON (default)")
    output.add_argument("--text", action="store_true", help="emit a compact human-readable report")
    args = parser.parse_args(argv)
    try:
        if not 1 <= args.max_files <= 50_000:
            raise ValueError("--max-files must be from 1 to 50000")
        root = project_root(args.project)
        report = audit(root, args.scene, args.max_files)
        payload = result("AnimationTrackAuditor", report["findings"], project=str(root),
                         scenes=report["scenes"],
                         limitations=[
                             "Static text audit of AnimationPlayer libraries and tracks; it does not run Godot or play animations.",
                             "Track node paths resolve against the scene and instanced child scenes; %Unique names resolve only as "
                             "the first path segment, and AnimationTree state machines are out of scope.",
                             "Property validation only flags documented Godot 3->4 renames; it cannot prove an arbitrary property "
                             "exists on a node type without the engine class database.",
                             "Method-track checks only run when the target node has a script, and skip a heuristic list of common "
                             "engine methods; a built-in method outside that list may be reported as missing.",
                             "Script play()/queue()/has_animation() checks resolve the call receiver ($Node, %Unique, get_node, self) "
                             "and only check calls targeting a known AnimationPlayer node, using literal names; calls through "
                             "variables, cross-scene players, AnimatedSprite2D.play(), and dynamic names are not resolved.",
                             "Binary .res resources and standalone animations not referenced by a player are not audited.",
                         ])
        if args.text:
            print(text_report(payload))
        else:
            emit(payload)
        return 2 if not payload["valid"] else 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError, RecursionError) as exc:
        if args.text:
            print(f"AnimationTrackAuditor: error: {exc}")
        else:
            print(json.dumps(agent_error("AnimationTrackAuditor", str(exc)), ensure_ascii=False,
                             separators=(",", ":")), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
