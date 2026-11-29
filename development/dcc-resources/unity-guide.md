# Unity source references and original samples

The saved MIT `AudioPluginInterface.h` supplies the API 0x010403 contract. The
original gain DSP module compiles against it and is consumed from its package by
an independent Windows x64 ABI host. Read `original/README.md` for its bounded
input/lifecycle contract. Live Unity recognition, Audio Mixer integration, audio
device behavior and real-time performance remain unverified.

`third-party/unity-native-rendering` supplies MIT interface headers and a D3D11
source subset. Other backends, GPU SDKs and build files are incomplete. UnityGLTF
provides selected MIT schema source and its package manifest for studying data
boundaries. It cannot be installed or compiled as a complete package from this
subset. Review dependencies before using it in a separately licensed project.

Original C#/asmdef and Built-in pipeline shader examples require a compatible
licensed Unity Editor to compile/run. URP/HDRP compatibility remains unverified.

Unity Editor and proprietary SDKs are absent. Unity Companion License 1.4 has a
valid Engine License connection condition and other restrictions. UCL packages
such as Unity.Mathematics remain pointers. UnityCsReference is Reference-Only;
its source is not mirrored or relabeled as open source.

Primary terms: https://unity.com/legal/licenses/unity-companion-license and
https://unity.com/legal/licenses/unity-reference-only-license . Exact MIT source
URLs, revisions, hashes and retained grants appear in `SOURCES.json`.
