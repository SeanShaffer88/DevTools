"""Audit Godot 2D/3D collision layer/mask wiring as a static occupant/scanner matrix.

Read-only. Reads serialized scene physics nodes (including instanced scenes),
project layer names, and literal layer/mask assignments in physics scripts, then
flags masks that scan layers nothing occupies, layers nothing scans, unnamed
layers in use, ray/shape casts that filter out the only objects they mask, and
Areas whose monitoring is off while collision signals are connected.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

from .agent_reports import AgentArgumentParser, agent_error, text_report
from .common import emit, finding, read_text, result
from .godot_project import (decode_value, parse_ext_resources, parse_sections, parse_settings,
                            project_root, relpath, resolve_res, section_properties, walk_project)
from .autoload_signal_graph_validator import normalize_node_path

PHYSICS_TYPES = {
    "2d": {"Area2D", "StaticBody2D", "RigidBody2D", "CharacterBody2D", "AnimatableBody2D",
           "PhysicalBone2D", "RayCast2D", "ShapeCast2D"},
    "3d": {"Area3D", "StaticBody3D", "RigidBody3D", "CharacterBody3D", "AnimatableBody3D",
           "PhysicalBone3D", "VehicleBody3D", "SoftBody3D", "RayCast3D", "ShapeCast3D"},
}
AREA_TYPES = {"Area2D", "Area3D"}
CAST_TYPES = {"RayCast2D", "ShapeCast2D", "RayCast3D", "ShapeCast3D"}
MAX_LAYER_BIT = 32
MASK_LIMIT = (1 << MAX_LAYER_BIT) - 1
EXTENDS_RE = re.compile(r"^\s*extends\s+([A-Za-z_][A-Za-z0-9_]*)", re.M)
ASSIGN_RE = re.compile(r"\bcollision_(layer|mask)\s*=\s*(\d+)\b")
SET_VALUE_RE = re.compile(r"\bset_collision_(layer|mask)_value\s*\(\s*(\d+)\s*,\s*(true|false)\s*\)")
SET_ALL_RE = re.compile(r"\bset_collision_(layer|mask)\s*\(\s*(\d+)\s*\)")
AREA_SIGNALS = {"body_entered", "body_exited", "area_entered", "area_exited",
                "body_shape_entered", "body_shape_exited", "area_shape_entered", "area_shape_exited"}


def _dimension(node_type: str) -> str | None:
    for dim, types in PHYSICS_TYPES.items():
        if node_type in types:
            return dim
    return None


def _bits(value: int) -> list[int]:
    return [bit for bit in range(1, MAX_LAYER_BIT + 1) if value & (1 << (bit - 1))]


def _node_local_path(name: str, parent: str, is_root: bool) -> str:
    if is_root:
        return "."
    if parent in {"", "."}:
        return name
    normalized = normalize_node_path(".", parent)
    return name if normalized == "." else normalized + "/" + name


def _under(prefix: str, local: str) -> str:
    if not prefix:
        return local
    return prefix if local == "." else prefix + "/" + local


def collect_scene(root: Path, scene: Path, prefix: str = "", depth: int = 0,
                  stack: tuple[Path, ...] = (), context: Path | None = None,
                  resolve_scripts: bool = False) -> tuple[dict[str, dict], list[dict]]:
    """Return {full node path: node record} and scene signal connections.

    Connection endpoints are resolved to full paths under the instance prefix,
    tagged with the top-level context scene so checks never cross scenes.
    With ``resolve_scripts``, each node record also carries its resolved script
    path (``script``) and an ``instanced`` flag for instance-root nodes.
    """
    if depth > 16:
        raise ValueError("scene instance nesting exceeds 16 levels")
    scene = scene.resolve(strict=True)
    if context is None:
        context = scene
    if scene in stack:
        raise ValueError("cyclic scene instance chain detected")
    text = read_text(scene)
    sections = parse_sections(text)
    ext = parse_ext_resources(text)
    nodes: dict[str, dict] = {}
    connections: list[dict] = []
    seen_root = False
    for section in sections:
        if section["kind"] == "connection":
            attrs = section["attrs"]
            try:
                source = _under(prefix, normalize_node_path(".", str(decode_value(attrs.get("from", '"."')))))
            except ValueError:
                source = None
            connections.append({
                "signal": str(decode_value(attrs.get("signal", '""'))),
                "from": source,
                "method": str(decode_value(attrs.get("method", '""'))),
                "context": relpath(root, context),
            })
            continue
        if section["kind"] != "node":
            continue
        attrs = section["attrs"]
        name = str(decode_value(attrs.get("name", '""')))
        parent = str(decode_value(attrs.get("parent", '"."')))
        is_root = not seen_root and parent in {"", "."}
        seen_root = True
        local = _node_local_path(name, parent, is_root)
        full = local if not prefix else (prefix if local == "." else prefix + "/" + local)
        props = section_properties(section)
        node_type = str(decode_value(attrs.get("type", '""')))
        record = nodes.setdefault(full, {"path": full, "type": "", "props": {},
                                         "scene": relpath(root, scene),
                                         "context": relpath(root, context), "source": "scene"})
        if node_type:
            record["type"] = node_type
        record["props"].update(props)
        if resolve_scripts:
            script_ref = attrs.get("script")
            if script_ref:
                match = re.search(r'ExtResource\(\s*"([^"]+)"\s*\)', script_ref)
                if match and match.group(1) in ext:
                    try:
                        script_path = resolve_res(root, str(decode_value(ext[match.group(1)])), must_exist=True)
                        record["script"] = relpath(root, script_path)
                    except (OSError, ValueError):
                        record["script"] = None
        instance_ref = attrs.get("instance")
        if instance_ref:
            record["instanced"] = True
            match = re.search(r'ExtResource\(\s*"([^"]+)"\s*\)', instance_ref)
            if match and match.group(1) in ext:
                try:
                    child = resolve_res(root, str(decode_value(ext[match.group(1)])), must_exist=True)
                    child_nodes, child_connections = collect_scene(
                        root, child, prefix=full, depth=depth + 1, stack=(*stack, scene),
                        context=context, resolve_scripts=resolve_scripts)
                    for path, child_record in child_nodes.items():
                        merged = nodes.setdefault(path, child_record)
                        if merged is not child_record:
                            merged["props"] = {**child_record["props"], **merged["props"]}
                            merged["type"] = merged["type"] or child_record["type"]
                            if resolve_scripts and "script" not in merged:
                                merged["script"] = child_record.get("script")
                    connections.extend(child_connections)
                except (OSError, ValueError) as exc:
                    record["instanceError"] = str(exc)
    return nodes, connections


def script_collision_values(text: str) -> dict:
    """Union of literal layer/mask bits assigned in a script (over-approximation)."""
    cleaned = re.sub(r"(?m)^\s*#.*$", "", text)
    values = {"layer": 0, "mask": 0}
    for match in ASSIGN_RE.finditer(cleaned):
        values[match.group(1)] |= int(match.group(2))
    for match in SET_ALL_RE.finditer(cleaned):
        values[match.group(1)] |= int(match.group(2))
    for match in SET_VALUE_RE.finditer(cleaned):
        if match.group(3) == "true":
            bit = int(match.group(2))
            if 1 <= bit <= MAX_LAYER_BIT:
                values[match.group(1)] |= 1 << (bit - 1)
    return values


def _layer_names(settings: dict) -> dict[str, dict[int, str]]:
    names: dict[str, dict[int, str]] = {"2d": {}, "3d": {}}
    for key, value in settings.get("layer_names", {}).items():
        match = re.fullmatch(r"(2d|3d)_physics/layer_(\d+)", key)
        if match and isinstance(value, str) and value.strip():
            bit = int(match.group(2))
            if 1 <= bit <= MAX_LAYER_BIT:
                names[match.group(1)][bit] = value.strip()
    return names


def _entry(record: dict, dim: str, kind: str, value: int) -> dict:
    return {"dimension": dim, "kind": kind, "value": value,
            "scene": record.get("scene"), "nodePath": record.get("path"),
            "type": record.get("type"), "source": record.get("source", "scene"),
            "script": record.get("script")}


def audit(root: Path, scenes: list[str], include_scripts: bool, require_named: bool,
          max_files: int) -> dict:
    findings: list[dict] = []
    settings = parse_settings(read_text(root / "project.godot"))
    names = _layer_names(settings)
    files = walk_project(root, {".tscn", ".gd"}, max_files=max_files)
    if scenes:
        scene_paths = [resolve_res(root, value if value.startswith("res://") else "res://" + value,
                                   must_exist=True) for value in scenes]
    else:
        scene_paths = [path for path in files if path.suffix.lower() == ".tscn"]

    objects: list[dict] = []
    connections: list[dict] = []
    for scene in sorted(set(scene_paths)):
        try:
            nodes, scene_connections = collect_scene(root, scene)
        except (OSError, ValueError) as exc:
            findings.append(finding("SceneGraphError", relpath(root, scene), "error", str(exc)))
            continue
        connections.extend(scene_connections)
        for record in nodes.values():
            dim = _dimension(record["type"])
            if dim is None:
                if record.get("instanceError"):
                    findings.append(finding("MissingInstanceScene", record["scene"], "error",
                                            record["instanceError"], nodePath=record["path"]))
                continue
            props = record["props"]
            is_cast = record["type"] in CAST_TYPES
            layer = 0 if is_cast else props.get("collision_layer", 1)
            mask = props.get("collision_mask", 1)
            for label, value in (("collision_layer", layer), ("collision_mask", mask)):
                if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > MASK_LIMIT:
                    findings.append(finding("InvalidCollisionValue", record["scene"], "error",
                                            f"{label} on {record['path']!r} is not a 0..{MASK_LIMIT} integer: {value!r}",
                                            nodePath=record["path"], property=label, value=value))
            layer = layer if isinstance(layer, int) and 0 <= layer <= MASK_LIMIT else 0
            mask = mask if isinstance(mask, int) and 0 <= mask <= MASK_LIMIT else 0
            objects.append({**record, "dimension": dim, "layer": layer, "mask": mask,
                            "isArea": record["type"] in AREA_TYPES, "isCast": is_cast,
                            "collideWithAreas": bool(props.get("collide_with_areas", False)),
                            "collideWithBodies": bool(props.get("collide_with_bodies", True)),
                            "monitoring": bool(props.get("monitoring", True))})

    if include_scripts:
        for path in files:
            if path.suffix.lower() != ".gd":
                continue
            text = read_text(path)
            extends = EXTENDS_RE.search(text)
            if not extends:
                continue
            dim = _dimension(extends.group(1))
            if dim is None:
                continue
            values = script_collision_values(text)
            if values["layer"] == 0 and values["mask"] == 0:
                continue
            objects.append({"path": None, "scene": None, "script": relpath(root, path),
                            "type": extends.group(1), "dimension": dim,
                            "layer": values["layer"], "mask": values["mask"],
                            "isArea": extends.group(1) in AREA_TYPES,
                            "isCast": extends.group(1) in CAST_TYPES,
                            "collideWithAreas": False, "collideWithBodies": True,
                            "monitoring": True, "source": "script"})

    dimensions: dict[str, dict] = {}
    for dim in ("2d", "3d"):
        occupants: dict[int, list[dict]] = {}
        scanners: dict[int, list[dict]] = {}
        dim_objects = [obj for obj in objects if obj["dimension"] == dim]
        for obj in dim_objects:
            entry = _entry(obj, dim, obj["type"], obj["layer"])
            for bit in _bits(obj["layer"]):
                occupants.setdefault(bit, []).append(entry)
            scan_entry = _entry(obj, dim, obj["type"], obj["mask"])
            for bit in _bits(obj["mask"]):
                scanners.setdefault(bit, []).append(scan_entry)
        used_bits = sorted(set(occupants) | set(scanners))
        layers = []
        for bit in used_bits:
            layers.append({"bit": bit, "name": names[dim].get(bit),
                           "occupants": occupants.get(bit, []),
                           "scanners": scanners.get(bit, [])})
            if bit not in names[dim]:
                findings.append(finding("UnnamedLayerInUse", "project.godot",
                                        "warning" if require_named else "info",
                                        f"{dim} physics layer {bit} is used but has no name in "
                                        f"layer_names/{dim}_physics/layer_{bit}",
                                        dimension=dim, bit=bit))
            if occupants.get(bit) and not scanners.get(bit):
                findings.append(finding("LayerNeverScanned", "project.godot", "info",
                                        f"{dim} physics layer {bit} ({names[dim].get(bit) or 'unnamed'}) has "
                                        f"{len(occupants[bit])} object(s) but no mask scans it",
                                        dimension=dim, bit=bit, occupants=len(occupants[bit])))
        for obj in dim_objects:
            where = obj["scene"] or obj["script"] or "project.godot"
            for bit in _bits(obj["mask"]):
                if not occupants.get(bit):
                    findings.append(finding("MaskTargetsEmptyLayer", where, "warning",
                                            f"{obj['type']} {obj['path'] or obj['script']!r} masks {dim} layer "
                                            f"{bit} ({names[dim].get(bit) or 'unnamed'}) but no audited object "
                                            "occupies that layer",
                                            dimension=dim, bit=bit, nodePath=obj["path"],
                                            script=obj.get("script")))
            if obj["isCast"]:
                masked = [bit for bit in _bits(obj["mask"]) if occupants.get(bit)]
                if masked:
                    all_areas = all(entry["type"] in AREA_TYPES
                                    for bit in masked for entry in occupants[bit])
                    all_bodies = all(entry["type"] not in AREA_TYPES
                                     for bit in masked for entry in occupants[bit])
                    if all_areas and not obj["collideWithAreas"]:
                        findings.append(finding("CastMissesAreas", where, "warning",
                                                f"{obj['type']} {obj['path'] or obj['script']!r} masks only "
                                                "Area layers but collide_with_areas is false; it will never hit them",
                                                dimension=dim, nodePath=obj["path"], bits=masked))
                    if all_bodies and not obj["collideWithBodies"]:
                        findings.append(finding("CastMissesBodies", where, "warning",
                                                f"{obj['type']} {obj['path'] or obj['script']!r} masks only "
                                                "body layers but collide_with_bodies is false; it will never hit them",
                                                dimension=dim, nodePath=obj["path"], bits=masked))
            if obj["isArea"] and not obj["monitoring"] and obj["mask"]:
                connected = any(conn["signal"] in AREA_SIGNALS and conn["from"] == obj["path"]
                                for conn in connections
                                if obj.get("context") and conn["context"] == obj["context"])
                if connected:
                    findings.append(finding("AreaMonitoringOff", where, "warning",
                                            f"Area {obj['path']!r} has monitoring=false but collision signals "
                                            "are connected; body/area_entered will not fire",
                                            dimension=dim, nodePath=obj["path"]))
        dimensions[dim] = {"objectCount": len(dim_objects), "layers": layers}

    if not objects:
        findings.append(finding("NoPhysicsObjects", str(root), "info",
                                "no serialized physics nodes or physics scripts were found"))
    return {"findings": findings, "dimensions": dimensions,
            "objects": [{k: obj.get(k) for k in ("scene", "path", "script", "type", "dimension",
                                                 "layer", "mask", "source")} for obj in objects]}


def main(argv=None):
    parser = AgentArgumentParser(description=__doc__, report_tool="CollisionLayerAuditor")
    parser.add_argument("project", type=Path)
    parser.add_argument("--scene", action="append", default=[],
                        help="limit to these .tscn res:// paths; repeatable (default: all scenes)")
    parser.add_argument("--scenes-only", action="store_true",
                        help="ignore literal layer/mask assignments in scripts")
    parser.add_argument("--require-named-layers", action="store_true",
                        help="escalate unnamed-layer findings from info to warning")
    parser.add_argument("--max-files", type=int, default=20_000)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="emit standard agent JSON (default)")
    output.add_argument("--text", action="store_true", help="emit a compact human-readable report")
    args = parser.parse_args(argv)
    try:
        if not 1 <= args.max_files <= 50_000:
            raise ValueError("--max-files must be from 1 to 50000")
        root = project_root(args.project)
        report = audit(root, args.scene, not args.scenes_only, args.require_named_layers, args.max_files)
        payload = result("CollisionLayerAuditor", report["findings"], project=str(root),
                         dimensions=report["dimensions"], objects=report["objects"],
                         limitations=[
                             "Static estimate from serialized scenes, project layer names, and literal script assignments; "
                             "runtime-spawned objects, conditional code paths, and dynamically built masks are invisible.",
                             "Script layer/mask values are a union of all literal assignments (over-approximation), "
                             "so they can hide a dead-mask warning but never invent one.",
                             "Nodes without explicit collision_layer/collision_mask use Godot's 1/1 defaults; "
                             "asset-health-guard separately flags those implicit defaults.",
                             "MaskTargetsEmptyLayer is a warning, not an error: the occupying object may live in an "
                             "unscanned scene or be created at runtime.",
                             "Only 2D/3D physics layers are audited; render and navigation layers are out of scope.",
                         ])
        if args.text:
            print(text_report(payload))
        else:
            emit(payload)
        return 2 if not payload["valid"] else 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError, RecursionError) as exc:
        if args.text:
            print(f"CollisionLayerAuditor: error: {exc}")
        else:
            print(json.dumps(agent_error("CollisionLayerAuditor", str(exc)), ensure_ascii=False,
                             separators=(",", ":")), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
