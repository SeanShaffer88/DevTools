# Real Editor integration

Original MIT harnesses. These opt-in tests consume the actual packages produced by
`Build-DccResources.ps1`; they do not replace its zero-capability offline checks.
Installed Editors are external prerequisites and are not redistributed here.

```powershell
Get-Help ./development/samples/Test-DccEditors.ps1 -Full
./development/samples/Build-DccResources.ps1 -WorkRoot C:/tmp/dcc-packages-new
./development/samples/Test-DccEditors.ps1 `
  -WorkRoot C:/tmp/dcc-editors-new `
  -PackedResourcesPath C:/tmp/dcc-packages-new/outputs `
  -BlenderPath 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' `
  -UnityPath 'C:/Program Files/Unity/Hub/Editor/6000.6.11f1/Editor/Unity.exe' `
  -AllowHostActions
```

Use new roots whose parents exist; adjust explicit installed paths. Omit one
Editor parameter to test only the other. The runner checks package hashes against
the supplied successful build receipt, x64 executable headers, owned path scopes,
fresh result nonces, mandatory assertions, process exit codes and bounded execution.
Logs, projects, samples, rendered images and process receipts remain under WorkRoot.
No existing user project or Blender add-on profile is opened; supported profile
paths are redirected. Unity can still read vendor-owned global preferences. Timeout/output
truncation/missing reports fail. License failure is unavailable, never a pass.

## Blender

The 5.2-authored extension is tested with installed Blender 5.3.0. The real
extension package is installed and enabled only in the owned profile. The gate
checks registration, operator geometry/bounds, actual undo/redo, cleanup, scene
creation, CPU image pixels, OBJ geometry roundtrip and a separate-process `.blend`
reopen. Blender offline mode is enabled. See [Blender gate](blender/README.md).

## Unity

Unity 6000.6 Windows x64, Built-in Render Pipeline, installed Mono Windows player
support and an already usable license are required. First launch compiles/imports
the original sources and configures the real packed native DLL with PluginImporter.
The second launch starts with that preload configuration, opens the Audio Mixer
Editor through its documented menu entry, and runs the real gate. No `-nographics`
flag is used: PlayMode and the built player inspect rendered FlatColor pixels.
No third-party packages are declared and Package Manager is disabled with `-noUpm`.

The original `Fixtures/DevToolsGain.mixer` is a version-specific serialized asset,
with one Master group, the native DevTools Gain effect and its exposed Gain
parameter. It contains no copied upstream scene, media, package or script. Its
authoring diagnostic used Unity 6000.6 internal Editor APIs to allocate the effect
parameter GUID, then serialized the owned asset. That diagnostic is not shipped
as a public generation API. Recreate through the Audio Mixer UI when migrating
versions; the public test adapter imports the existing original asset and uses
`AudioMixer.SetFloat`/`GetFloat` and `AudioRenderer`.

SDK header API 1.4.3 and the minimum host API are separate: the installed 6000.6
host reports 1.4.2 and an 80-byte effect state. The gain effect supports that
state, retains its size guard and uses none of 1.4.3's ambisonic output flags.
The independent packaged consumer checks 1.4.2 processing and rejects 1.4.1.
The actual Mixer gate records baseline/doubled amplitudes and a gain ratio near
2 in offline engine capture; no sound needs to reach an audio device. Recording
is stopped on cleanup. Render is called once per Update, including zero-sample
frames, with the actual mono/stereo output channel count.

The Editor gate saves/reopens the scene, enters real PlayMode, verifies the
sample's FixedUpdate rotation and shader pixels, then builds a Mono Windows x64
player. That player repeats rotation, graphics and Mixer DSP checks, writes a
nonce-bound result and exits. Other platforms, pipelines, hardware audio, broad
GPU compatibility and realtime performance are outside these gates.

## Host boundaries

These are trusted host processes, **not** network-denied AppContainer evidence.
The runner redirects supported profile, temp, cache and log paths, disables
Blender online access and Unity package restore. Unity licensing services,
vendor/OS graphics caches, local IPC/debugger listeners and vendor-owned state
may still be used outside WorkRoot; no global cleanup or settings changes are
attempted. Do not infer zero host footprint or blocked network from this test.
No license activation, login, EULA acceptance, installation or updates occur.

The separate [hardware output and realtime DSP gate](REALTIME-AUDIO.md) uses normal
wall-clock playback, process-only capture, selected hardware-session routing and
optional native callback instrumentation. Its reports qualify that bounded
workload; they do not convert this offline capture gate into hardware evidence.

## Official API references

- [Unity 6000.6 command line](https://docs.unity3d.com/6000.6/Documentation/Manual/EditorCommandLineArguments.html)
- [PluginImporter preload](https://docs.unity3d.com/6000.6/Documentation/ScriptReference/PluginImporter-isPreloaded.html)
- [Editor PlayMode](https://docs.unity3d.com/6000.6/Documentation/ScriptReference/EditorApplication.EnterPlaymode.html)
- [AudioMixer SetFloat](https://docs.unity3d.com/6000.6/Documentation/ScriptReference/Audio.AudioMixer.SetFloat.html)
- [AudioRenderer Render](https://docs.unity3d.com/6000.6/Documentation/ScriptReference/AudioRenderer.Render.html)
- [BuildPipeline](https://docs.unity3d.com/6000.6/Documentation/ScriptReference/BuildPipeline.BuildPlayer.html)
