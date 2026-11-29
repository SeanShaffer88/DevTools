# Offline Physics Lab

Original MIT-licensed Godot 4.7.2 GDScript sample, using the saved standard
Windows editor and matching Windows x64 export templates. No addons, Android
SDK, package restore, or network connection is required. The canonical physics
guide is [../../../godot/docs/physics-resources.md](../../../godot/docs/physics-resources.md).
The API references used are the saved `RigidBody3D` and `CollisionObject3D` XML
under `godot/physics/vendor/godot-physics-api/doc/classes` (engine commit
`ed1daf0bf001b61586d9930840f2f1394092c079`).

Two real Jolt rigid bodies fall onto a static floor, bounce and settle. Shapes,
collision layers/masks, material friction/bounce and damping are explicit. All
geometry is original and generated in code; no external media are loaded.
[mockup.svg](mockup.svg) records the design before the scene implementation.

## Build And Run Offline

Use Windows and PowerShell 7 with an installed Python 3.10+ standard library.
The Python host only verifies and extracts saved archives as data; all Godot
execution runs under the existing zero-capability AppContainer helper. Choose a
new absolute root outside DevTools whose parent already exists:

```powershell
pwsh -NoProfile -File development/samples/Build-GodotPhysics.ps1 -WorkRoot C:/Build/PhysicsLab
```

The runner verifies saved part/archive/license identities, extracts only the
editor and Windows x64 templates, checks the actual editor version, parses and
imports the project, exports `outputs/OfflinePhysics.exe` plus `.pck`, and runs
the exported executable headlessly. It requires exactly 15 successful assertions
over 360 active physics ticks: Jolt selection, body creation, pause/resume input
dispatch, paused-body stability, falling, floor contacts, finite state, resting
height and settled velocity. A 120-second process deadline bounds each stage.
`verification.json` and `results/` retain actual exits, logs, isolation/cleanup
evidence and export artifact hashes. Errors, absent test results and incomplete
assertion counts fail the runner.

Editor import/export currently emit two `get_filesystem_type` diagnostics each
because the Windows container denies the editor's volume-root query. Only that
exact known two-line diagnostic is classified `PassedWithDiagnostics`; full
stderr is retained. The volume query remains unverified. Other engine/script
errors fail. The exported physics runtime has no such diagnostic. Permissions
are not broadened to hide this limitation.

## Interactive Use And Limits

Open `project.godot` in the saved matching editor, or run both exported files
together on Windows. R resets the scene, Space pauses/resumes, Escape exits.
The root accepts controls while paused; rigid bodies explicitly remain pausable.
The automated check injects Godot input events, not physical keyboard events.
The separate [graphical host adapter](../graphical-godot/README.md) checks the
original viewport pixels and pause/resume/reset/quit input dispatch with Godot
4.7.2 on one Windows OpenGL adapter, with Dummy audio. Physical keyboard
interaction, accessibility and other OS/GPU configurations remain unverified.
This small fixture does
not benchmark Jolt, establish cross-machine determinism, or validate third-party
soft-body, rope, water or golf addons.

Original source uses [../LICENSE](../LICENSE). Outputs include that license and
the saved Godot license/component copyright notices. Build caches, temporary
state, requests and artifacts stay in the new disposable root. The isolation
helper restores owned ACLs, removes its profile and temporary drive alias, and
terminates its process job. No installer, device, service or signing key is used.
