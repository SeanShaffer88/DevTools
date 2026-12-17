# CollisionLayerAuditor

Build a static 2D/3D collision layer/mask matrix for a Godot project and flag wiring that fails silently at runtime. Read-only: it never modifies scenes, scripts, or project settings.

```powershell
python -m ai_tools collision-layer-auditor C:\Game
python -m ai_tools collision-layer-auditor C:\Game --scene res://levels/level1.tscn --require-named-layers
python -m ai_tools collision-layer-auditor C:\Game --scenes-only --text
```

Argument: a Godot project directory (containing `project.godot`).

Options:

- `--scene <res://path>` — limit to specific `.tscn` scenes; repeatable. Default: all scenes.
- `--scenes-only` — ignore literal `collision_layer`/`collision_mask` assignments in scripts.
- `--require-named-layers` — escalate unnamed-layer findings from info to warning.
- `--max-files` — scan bound, default 20,000 (maximum 50,000).
- `--text` — human-readable output instead of compact JSON.

What it reads: serialized physics nodes (`Area2D/3D`, `StaticBody2D/3D`, `RigidBody2D/3D`, `CharacterBody2D/3D`, `AnimatableBody2D/3D`, `PhysicalBone2D/3D`, `VehicleBody3D`, `SoftBody3D`, `RayCast2D/3D`, `ShapeCast2D/3D`), including nodes inside instanced child scenes; project layer names from `[layer_names]`; and literal layer/mask assignments in scripts whose `extends` is a physics type. Nodes without explicit values use Godot's `1`/`1` defaults.

Findings:

| Code | Severity | Meaning |
| --- | --- | --- |
| `InvalidCollisionValue` | error | A layer/mask value is not a 0..4294967295 integer. |
| `SceneGraphError` / `MissingInstanceScene` | error | A scene or instanced child could not be parsed/resolved. |
| `MaskTargetsEmptyLayer` | warning | A mask scans a layer no audited object occupies. |
| `CastMissesAreas` / `CastMissesBodies` | warning | A ray/shape cast masks only areas (or only bodies) but the matching `collide_with_*` flag is off. |
| `AreaMonitoringOff` | warning | An Area has `monitoring=false` while collision signals are connected. |
| `UnnamedLayerInUse` | info (warning with `--require-named-layers`) | A used layer has no project layer name. |
| `LayerNeverScanned` | info | An occupied layer is scanned by no mask. |
| `NoPhysicsObjects` | info | Nothing to audit. |

Exit codes: `0` pass (warnings/info may remain), `1` invalid input/runtime/IO error, `2` an error-severity finding. Output carries `dimensions` (per-dimension layer matrix with occupants and scanners) and `objects[]`. `--text` renders a compact human-readable report; JSON (default) uses the shared agent envelope (`status`, `summary`, `issues[]`).

Limitations: static estimate only — runtime-spawned objects, conditional code paths, and dynamically built masks are invisible; script values are a union of all literal assignments (over-approximation that can hide a dead-mask warning but never invent one); `MaskTargetsEmptyLayer` is a warning because the occupant may live in an unscanned scene or be created at runtime; only physics layers are audited, not render/navigation layers. `asset-health-guard` separately flags physics nodes that rely on implicit defaults.

Source and license: original implementation under this repository's MIT license. Layer/mask semantics follow the official Godot physics documentation; no external code was copied. See [`docs/GODOT-TOOL-RESEARCH-2026-12.md`](../../../docs/GODOT-TOOL-RESEARCH-2026-12.md).
