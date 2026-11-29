# Blender 5.2.5 LTS reference coding

Consult the matching GPL API/templates in `third-party/blender-api` before writing
Blender integration. `addon_add_object.py` demonstrates mesh construction and
registration. RNA mesh/main API implementation and bpy.utils source give the
implementation context. The extension manifest template and CLI validator record
archive structure. These are API source references; generated API HTML is absent.

The full source archive is `blender-source-5.2.5` in the acquisition inventory.
Building Blender itself also requires external libraries/submodules/SDKs and a
suitable build environment. Those dependencies are incomplete; no engine binary
was downloaded or rebuilt.

Four matching Manual 5.2 prose adaptations cover modeling, rigid bodies, rendering
and animation. Their attribution/change notices and separate LICENSE apply.
Embedded code/images/directives were omitted. Use the GPL API/template pack or
original MIT examples when writing code.

Original orientation notes: model geometry first, assign materials and lights,
then choose a renderer. EEVEE emphasizes interactive rendering, Cycles uses path
tracing, and Workbench supports viewport-style inspection. Animation changes
properties over time; rigging adds controls. Active rigid bodies are simulated,
while passive bodies provide collision surfaces. These notes restore context
lost when the adapted excerpts omit cross-references; inspect the pinned source
or provision the full matching manual for complete workflows.

The sample runner packages a Blender extension and checks Python syntax, pure
mesh behavior and consumption from its ZIP. To check actual integration, use a
separately provisioned Editor with the opt-in host integration runner:

```powershell
pwsh -NoProfile -File development/samples/Test-DccEditors.ps1 `
  -WorkRoot C:/tmp/my-new-blender-proof `
  -BlenderPath 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' `
  -PackedResourcesPath C:/tmp/my-dcc-build/outputs -AllowHostActions
```

`PackedResourcesPath` must contain fresh hash-verified artifacts and
`verification.json` from `Build-DccResources.ps1`; the new WorkRoot must be
outside the checkout. Read both runners' help before use.

The actual installed Blender 5.3.0 (`02f0899d78e3`) passed 34 named checks:
install/enable the packed extension in a disposable local repository, verify
installed bytes and operator topology/bounds, actual undo/redo with explicit
background undo-stack boundaries, disable/deregister, preserve original scenes,
build an owned scene, render a spatially varying 32x32 CPU Cycles image, OBJ
geometry roundtrip, and save/reopen `.blend` in a separate process. Test artifacts,
package/template identities, logs and nonce-bound results remain under WorkRoot.
This qualifies this integration subset on 5.3; the saved reference sources remain
5.2.5 and that Editor version has not been executed.

Configuration, extension repository and temporary paths are redirected to the
owned root. `--offline-mode` disables Blender online access; it is not an OS
network sandbox. Interactive shortcuts/UI/accessibility, GPU rendering, other
formats and complete Blender source builds remain unverified. See the
[gate contract](editor-integration/blender/README.md).
