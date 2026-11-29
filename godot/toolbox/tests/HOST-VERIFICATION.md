# Godot toolbox host verification

Run from the repository root with PowerShell7:

```powershell
./development/samples/Test-GodotToolbox.ps1 -GodotPath '<saved Godot4.7.2 console EXE>' -WorkRoot 'C:/tmp/new-toolbox-proof' -AllowHostActions
```

Provide the original console executable with its GUI sibling. The runner copies and hash-checks both into a new external directory, places `_sc_` beside the owned binaries, and copies only the first-party toolbox fixtures. [Godot self-contained mode](https://docs.godotengine.org/en/stable/tutorials/io/data_paths.html#self-contained-mode) keeps editor data/settings/cache in owned `engine/editor_data`; actual editor_settings-4.7.tres is required. Temporary/profile environment paths are also owned. Driver caches and other host writes are not certified absent. Processes have bounded output/time and owned Windows jobs; this is not an OS security or network sandbox. Artifacts are retained for inspection. No existing directory is overwritten or removed.

Every engine command selects Dummy audio. Nine original suites execute103 assertions, four positive CLIs return0, and five intentionally defective fixtures must return2 with corresponding report findings. Image-load warnings concern these editor/CLI visual fixtures; export compatibility is not claimed. The optional graphical editor phase discovers nine actual dock script instances, runs Asset Health and Export Doctor locally, disables/re-enables Asset Health, verifies one restored instance, writes23 checks and exits. `-SkipEditor` explicitly leaves editor qualification incomplete.

The verification plugin is copied into the owned project only, never installed globally. It exercises supported EditorInterface APIs and canonical dock handlers, without physical input, screen-reader, exported-game, actual multiplayer, cloud or plugin-manager claims. NetworkSimulator here is an in-memory fixture. Source hashes, raw logs, expected process statuses and version are retained. Original MIT first-party code uses no added runtime packages.
