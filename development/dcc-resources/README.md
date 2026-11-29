# Blender and Unity offline development resources

This pack combines pinned source references with original consumable samples.
It includes source, SDK headers and prose; Blender and Unity Editor binaries are not bundled.
Start with [Blender](blender-guide.md), [Unity](unity-guide.md) and
[original module contracts](original/README.md).

`SOURCES.json` records each selected upstream file, exact revision, raw-byte hash,
retained license and scope. The full Blender 5.2.5 LTS source ZIP is indexed by
`development/acquisitions/inventory.json`. External build dependencies are incomplete.

- Blender API implementation, operator/add-on/manifest templates and API notes:
  GPL source from the same 5.2.5 commit as the source ZIP.
- Blender Manual 5.2: four prose adaptations under CC BY-SA 4.0, attributed to
  Blender Documentation Team. Code, scripts, directives, images, icons and logos
  are omitted; raw/stored identities and modifications are recorded separately.
- Unity NativeAudio and NativeRendering SDK references: exact MIT source files.
  SDK availability alone does not establish graphics/audio engine integration.
- UnityGLTF 2.25.1: a narrow MIT schema-source/dependency reference. Omitted files,
  Unity/Newtonsoft and conditional UCL dependencies prevent package installation.
- Original MIT Blender mesh/scene/extension and Unity DSP/C#/shader examples have
  separate contracts, bounded tests and explicit engine execution limits.

Run `development/samples/Build-DccResources.ps1 -WorkRoot NEW_ABSOLUTE_PATH` for
isolated offline package consumption and native SDK ABI checks. Read its help
before first use. The runner requires no downloads, vendor sign-in or Editor.

Original MIT, upstream SDK MIT, Blender GPL and adapted manual CC BY-SA retain
separate boundaries. `compatibility.json` records scope and maintenance.
The separate opt-in [real Editor integration](editor-integration/README.md) exercises
installed Blender 5.3 and Unity 6000.6 with disposable projects/profiles and actual
packed artifacts. Its receipts distinguish Editor, graphics, Mixer and player
checks from the network-denied package build. The separate [realtime audio gate](editor-integration/REALTIME-AUDIO.md)
tests hardware-session routing and native callback budgets. Physical audibility,
acoustic latency, broad GPU/platform compatibility and long-load reliability remain unverified.
