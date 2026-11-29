# Unity source references and original samples

The saved MIT `AudioPluginInterface.h` supplies the API 0x010403 contract. The
original gain DSP module compiles against it and is consumed from its package by
an independent Windows x64 ABI host. Read `original/README.md` for its bounded
input/lifecycle contract. The opt-in [real Editor integration](editor-integration/README.md)
adds actual Unity 6000.6.11f1 Windows x64 compilation, PlayMode, shader pixels,
Audio Mixer DSP and player build/run gates. The separate [realtime audio gate](editor-integration/REALTIME-AUDIO.md)
records selected NVIDIA HDMI session routing, process-only capture and timed DSP-core
spans against buffer-period budgets. Physical audibility is user-confirmed for one
Soundcore Boom 2 playback; acoustic latency remains on hold with no ETA or accepted
estimate. Other audio devices, long/load soaks and broad realtime guarantees remain
unverified.

`third-party/unity-native-rendering` supplies MIT interface headers and a D3D11
source subset. Other backends, GPU SDKs and build files are incomplete. UnityGLTF
provides selected MIT schema source and its package manifest for studying data
boundaries. It cannot be installed or compiled as a complete package from this
subset. Review dependencies before using it in a separately licensed project.

Original C#/asmdef and Built-in pipeline shader examples require a compatible
licensed Unity Editor to compile/run. The real integration runner targets installed
6000.6 Windows x64 and the Built-in pipeline; URP/HDRP compatibility remains unverified.

Unity Editor and proprietary SDKs are not redistributed in DevTools. Unity Companion License 1.4 has a
valid Engine License connection condition and other restrictions. UCL packages
such as Unity.Mathematics remain pointers. UnityCsReference is Reference-Only;
its source is not mirrored or relabeled as open source.

Primary terms: https://unity.com/legal/licenses/unity-companion-license and
https://unity.com/legal/licenses/unity-reference-only-license . Exact MIT source
URLs, revisions, hashes and retained grants appear in `SOURCES.json`.
