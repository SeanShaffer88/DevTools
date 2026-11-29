# Blender Editor integration gate

Original MIT DevTools test adapter. Use the opt-in `Test-DccEditors.ps1` runner;
this script is trusted code executed by Blender, not a sandbox or general archive
installer. It must receive the hash-verified `blender-addon.zip` produced by
`Build-DccResources.ps1`, the canonical original `scene_template.py`, a new
external engine work directory, and an isolated Blender profile supplied by the
runner. It neither saves global user preferences nor installs to a user add-on
directory. The local extension repository and all test artifacts remain in the
owned work directory for inspection.

The real Editor installs and enables the extension from disk, checks installed
member hashes, runs its operator, verifies mesh topology/bounds, then disables it
and verifies deregistration. Undo/redo uses Blender's actual background undo
stack, with explicit `undo_push` boundaries because no interactive editor event
loop creates them. This checks datablock restoration, not interactive shortcuts.

The canonical scene builder preserves existing scenes. The adapter adds an owned
camera/light/material, renders a 32 by 32 CPU Cycles image, checks spatial pixel
variation, round-trips OBJ geometry and saves a `.blend`. A second independent
Blender process reopens that file and verifies scene configuration and topology.
The run nonce, package/template identities and output hashes are retained in
`result.json`. Initial success is `awaiting-reload`; only the second process can
produce `valid: true` and `status: passed`. Missing/nonmatching nonces and test
failures exit nonzero with `--python-exit-code`.

Qualified locally with Blender 5.3.0, build `02f0899d78e3`, on Windows x64; saved
Blender source references remain 5.2.5. Actual installed `--help`, RNA and shipped
`scripts/addons_core/bl_pkg/bl_extension_ops.py` establish the operator interfaces.
Official references: [operators](https://docs.blender.org/api/current/bpy.ops.wm.html),
[undo](https://docs.blender.org/api/current/bpy.ops.ed.html),
[command line](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html).

`--offline-mode` disables Blender internet access, but this host Editor test is
not an OS-level network denial proof. It does not qualify interactive UI,
accessibility, GPU rendering, arbitrary import formats or other Blender versions.
