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
separately provisioned Blender 5.2 test profile, install the generated
`blender-addon.zip` from disk, enable it and invoke DevTools Grid. Check mesh
creation, undo and clean disable/unregister. These engine checks remain unrun.
