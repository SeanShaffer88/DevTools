# Unity editor and selected open SDK references

Status: **restricted-with-original**. Unity Editor is not installed or mirrored.

Acquired archive IDs: none. Selected MIT Native Audio and Native Rendering SDK
source files are separately pinned in `development/dcc-resources/SOURCES.json`.
The original gain DSP sample compiles against the saved audio interface and can
be exercised by its independent ABI host. This does not establish live Unity
Editor, audio mixer, rendering, importing or deployment behavior.

The original engine-neutral contracts in `original/offline_contracts.py` remain
available. Additional original Unity C#/shader templates require a separately
licensed compatible Editor for execution. Read `../dcc-resources/unity-guide.md`.

Unity Companion License 1.4 grants specified reproduction/modification/distribution
rights only when exercised in connection with authoring/distributing games,
applications or projects under a valid Unity Engine License, with further
restrictions. A generic public resource mirror is not assumed to meet that
condition. Unity.Mathematics and other UCL packages are therefore pointer-only
here. UnityCsReference uses the Unity Reference-Only License; its source is not
mirrored or relabeled as open source.

Primary terms: https://unity.com/legal/licenses/unity-companion-license
and https://unity.com/legal/licenses/unity-reference-only-license .
Exact MIT SDK revisions, hashes and retained grants are in the DCC manifest.
No vendor account terms have been accepted by these acquisition scripts.
