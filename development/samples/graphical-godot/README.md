# Graphical Godot Verification

Original MIT adapter; uses the license in `development/samples/LICENSE`.
Read `Get-Help development/samples/Test-GraphicalGodot.ps1 -Full` before use.

```powershell
./development/samples/Test-GraphicalGodot.ps1 -WorkRoot C:/tmp/godot-graphics-new `
  -GodotArchive C:/DevTools/development/acquisitions/payloads/godot-win-x64/Godot_v4.7.2-stable_win64.exe.zip `
  -AllowHostActions
```

The archive must match the current acquisition inventory. Both original engine
executable names are preserved: the console executable is a wrapper for its sibling.
The runner copies the canonical physics sample into a new external directory,
imports it, opens one graphical window, verifies its own viewport image and both
colored bodies, and exercises Space pause/resume, R reset and Escape quit through
actual Godot input dispatch. Audio is explicitly `Dummy`. No user project is opened.

Local qualification used Godot 4.7.2, OpenGL compatibility and an NVIDIA GeForce
RTX 5050 on Windows. The ten checks include paused-body stability, reset topology
and clean process exit. This is one adapter/driver, not a GPU/OS matrix, physical
keyboard, assistive-technology, visual-design or performance certification.

Host graphics is separate from the existing zero-capability headless build and
its expected restricted volume-query diagnostics. These permissions are not
broadened. Host execution is not OS network denial; vendor/driver caches can exist
outside the supported redirected profile paths. Reports, command exits, original
source identities and only the owned viewport PNG remain in WorkRoot.

Official APIs: [Input](https://docs.godotengine.org/en/stable/classes/class_input.html),
[RenderingServer](https://docs.godotengine.org/en/stable/classes/class_renderingserver.html).
