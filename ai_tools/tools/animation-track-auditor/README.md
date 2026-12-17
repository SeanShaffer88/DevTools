# AnimationTrackAuditor

Statically validate Godot `AnimationPlayer` track paths, root nodes, method tracks, and requested animation names. Track paths are strings resolved at runtime, so a renamed node or a Godot 3→4 property rename fails silently; this tool catches those before play. Read-only: it never runs Godot or modifies resources.

```powershell
python -m ai_tools animation-track-auditor C:\Game
python -m ai_tools animation-track-auditor C:\Game --scene res://actors/hero.tscn --text
```

Argument: a Godot project directory (containing `project.godot`).

Options:

- `--scene <res://path>` — limit to specific `.tscn` scenes; repeatable. Default: all scenes.
- `--max-files` — scan bound, default 20,000 (maximum 50,000).
- `--text` — human-readable output instead of compact JSON.

What it reads: `AnimationPlayer` nodes and their `libraries` (inline `AnimationLibrary`/`Animation` subresources and external `.tres` chains), `root_node`, and `autoplay`; each animation's tracks; the scene node tree including instanced child scenes and `%Unique` names; and literal `play()`/`play_backwards()`/`queue()`/`has_animation()`/`get_animation()`/`set_current_animation()` calls in scripts attached to nodes in the same scene.

Findings:

| Code | Severity | Meaning |
| --- | --- | --- |
| `TrackNodeMissing` | error | A track's NodePath does not resolve to a node in the scene/instance chain. |
| `TrackPropertyLegacy` | error | A track uses a documented Godot 3 property name (e.g. `rect_position` → `position`). |
| `RootNodeMissing` | error | The player's `root_node` does not resolve. |
| `AutoplayMissing` | error | `autoplay` names an animation the player's libraries do not provide. |
| `ScriptAnimationMissing` | error | A scene script requests an animation no player in that scene provides. |
| `AnimationLibraryMissing` | error | A library reference could not be resolved. |
| `MethodTrackMissing` | warning | A method track calls a method absent from the target node's script (heuristic engine-method list skipped). |
| `DuplicateTrack` | warning | Two value/transform/bezier tracks animate the same path in one animation. |
| `SceneGraphError` | error | A scene could not be parsed. |
| `NoAnimationPlayers` | info | Nothing to audit. |

Exit codes: `0` pass (warnings/info may remain), `1` invalid input/runtime/IO error, `2` an error-severity finding. Output carries `scenes[]` with each player's animations and track count. `--text` renders a compact human-readable report; JSON (default) uses the shared agent envelope (`status`, `summary`, `issues[]`).

Limitations: `%Unique` names resolve only as the first path segment; `AnimationTree` state machines, binary `.res` resources, and standalone animations not referenced by a player are out of scope; property validation only flags documented 3→4 renames (it cannot prove an arbitrary property exists without the engine class database); method-track checks run only when the target has a script and skip a heuristic list of common engine methods; script animation-name checks resolve the call receiver (`$Node`, `%Unique`, `get_node`, `self`) and only check calls that target a known AnimationPlayer node, using literal names — calls through variables, cross-scene players, `AnimatedSprite2D.play()`, and dynamic names are not resolved. For SpriteFrames frame/FPS contracts use `spriteframes-sync-validator` instead.

Source and license: original implementation under this repository's MIT license. Failure modes and property renames follow official Godot documentation and issue reports; no external code was copied. See [`docs/GODOT-TOOL-RESEARCH-2026-12.md`](../../../docs/GODOT-TOOL-RESEARCH-2026-12.md).
