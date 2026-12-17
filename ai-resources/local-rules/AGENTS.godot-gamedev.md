# Godot 4 Game Development Rules

- Use Godot 4.x only. Do not add Unity or Unreal dependencies.
- Target Windows 11 x64; omit ARM64 Windows targets. Android exports may be added when the project requires them.
- Read the project's `godot/AGENTS.md` and `godot/manifest.json` (or `ai-bundle.md`) before changing architecture or export settings.
- Preserve scene/resource UIDs; verify them with the project's Godot tooling instead of guessing or regenerating IDs.
- Keep node paths, signals, autoloads, and resource references explicit and stable.
- Before completion, run `godot --headless --path . --quit` and the project's test suite when available. Report unavailable checks honestly.
- Inspect asset paths and size budgets. Do not delete or quarantine files without review.
