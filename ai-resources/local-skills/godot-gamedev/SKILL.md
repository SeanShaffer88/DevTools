---
name: godot-gamedev
description: Build, verify, and ship Godot 4.x games (GDScript, C#, C++ GDExtension) on Windows 11 x64 and Android with DevTools Godot checks and 3D-to-2D sprite pipelines. No Unity or Unreal.
---

# Godot 4.x Game Development

## Engine & Platform Contract
- Engine: **Godot 4.x** (GDScript, C#, or C++ GDExtension). Never introduce Unity or Unreal dependencies.
- Host: **Windows 11 x64** (no ARM64 Windows targets).

## Workflow
1. Read `godot/AGENTS.md` and `godot/manifest.json` (or `godot/ai-bundle.md`) before changing project structure, scenes, or export presets.
2. Keep scenes (`.tscn`) and resources (`.tres`) clean:
   - Never hand-edit `uid://` hashes blindly; verify UIDs and orphan assets with DevTools `ai_tools/` Godot checkers (`GodotUidCacheAuditor`, `ScenePrefabSweeper` in report-only mode first).
   - Keep node paths, signals, and autoloads typed and deterministic.
3. For 3D-to-2D sprite workflows, use `godot/3d-to-2d/` (anchor/pivot alignment, impostor billboard baking, diff/regression packing) and `godot/toolbox/` editor addons.
4. Verify headless before declaring done:
   - Run `godot --headless --path . --quit` to catch parse/load errors.
   - Run GUT / GdUnit4 test suites headless when present.
   - Check asset size budgets with DevTools `Test-GameAssets.ps1`.
