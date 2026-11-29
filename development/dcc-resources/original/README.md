# Original Blender and Unity resources

Version 1.0.0; MIT; maintained with DevTools. No network or background services.
Canonical implementation lives here; generated sample packages consume these files.

## Blender 5.2 LTS

`blender/asset_mesh.py` is a pure Python mesh generator/validator. `grid(size,
divisions)` returns vertices and counter-clockwise quads; `mesh_summary` validates
counts/indices/finite coordinates and returns bounds. Units are metres, Z-up.
The cap is 128 subdivisions and 20,000 validated vertices/faces.

`devtools_grid/__init__.py` adapts this module to Blender's mesh data API. The build
runner packages **one** canonical `asset_mesh.py` alongside the add-on adapter and
`blender_manifest.toml` at ZIP root, following the saved 5.2 extension template.
Use Blender's Install from Disk for `blender-addon.zip` in a test profile;
installation itself remains unverified. Do not overwrite existing add-ons. Invoke
`bpy.ops.mesh.devtools_grid()` explicitly after enabling it. Registration has no
file writes; invoking the operator creates a mesh/object in the current collection.
`scene_template.build_scene(bpy)` creates a new scene without replacing/saving
existing scenes. It intentionally contains no camera, automatic rendering or export.

Python syntax, pure logic and packed-module consumption are tested. Blender bpy,
add-on registration, UI/undo, scene import, rendering and export are **unverified**:
no Blender executable is required or bundled. The API pointers and pinned upstream
templates in the sibling third-party set are the reference for engine integration.

## Unity native gain module

`unity/native-gain/gain.cpp` consumes the exact saved MIT
`AudioPluginInterface.h` (API 0x010403). The x64 Windows DLL exports
`UnityGetAudioEffectDefinitions` with one effect, DevTools Gain, one linear Gain
parameter [0,4], default 1. Lifecycle allocation is outside process; process uses
no allocation, I/O, synchronization locks or telemetry. Parameter changes use a
compile-time-verified lock-free atomic. Host must serialize create/release with
other callbacks and provide valid SDK state/buffer storage. Null pointers, incomplete
state, old host API, invalid parameter/channel/frame bounds, overlapping nonidentical
buffers and non-finite input are rejected. Invalid processing writes no output.
Zero frames permits null buffers. Equal in/out channel counts 1..32, frames 0..65536;
the bounded product prevents integer overflow. Exact in-place processing is supported.
Finite overflow is saturated; this example does not smooth parameter changes or
guarantee click-free audio. Limits are deliberate, not full production DSP coverage.

Build with `development/samples/Build-DccResources.ps1 -WorkRoot NEW_ABSOLUTE_PATH`.
The independent consumer loads the DLL extracted from the actual hash-manifested
ZIP, tests ABI/lifecycle/numerics/guards and unloads it. Bundles include sources,
original MIT license, SDK header and its separate upstream license/provenance.
No Unity Editor binary/license is installed or redistributed. Native ABI tests are
**not** Unity Editor recognition, Mixer integration, audio device, performance,
other architectures or release qualification.

For a licensed Unity project, place your built `AudioPluginDevToolsGain.dll` in
`Assets/Plugins/x86_64`, review its platform importer settings (Windows x86_64 only),
then verify DevTools Gain in an Audio Mixer effect menu. Consult the official
[native DSP integration guide](https://docs.unity3d.com/6000.0/Documentation/Manual/AudioMixerNativeAudioPlugin.html).
Unity prefix `AudioPlugin` is intentional. No binary is committed as a shipped release.

## Unity templates (engine checks unverified)

`unity/Runtime` supplies an assembly definition and a fixed-step rotation component.
Copy into a new Unity 6.0 project after reviewing conventions. It modifies only the
attached transform. FixedUpdate rotation is a demonstration, not a Rigidbody motion
controller. `unity/Shaders/FlatColor.shader` targets Built-in Render Pipeline only;
it is not an URP/HDRP shader. These need the actual licensed Editor to compile/run.
No stub UnityEngine assembly or mock execution is presented as engine proof.

Official API source pointers appear beside the code. Dependency/header provenance
is in `../SOURCES.json`. See the generated verification JSON for exact command exits,
artifact hashes and limitations; do not infer engine readiness from syntax checks.
