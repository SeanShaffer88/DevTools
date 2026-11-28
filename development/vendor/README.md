# Pinned Offline References

These are small, unchanged source snapshots for text search and implementation reference. `SOURCES.json` records every original URL, immutable Git revision, capture time, exact size, SHA-256, attribution and validation limit. The license files beside each snapshot govern that snapshot. The original DevTools pack license does not replace them.

| Snapshot | Local Material | Attribution And Terms |
| --- | --- | --- |
| Windows keyboard | Keyboard interaction and event documentation | Microsoft and contributors. Documentation CC BY 4.0, code MIT. See `windows-keyboard/LICENSE` and `LICENSE-CODE`. |
| Godot 4.5 manual subset | Input examples, saving games, Android export | Juan Linietsky, Ariel Manzur and the Godot community. CC BY 3.0. See `godot-manual/LICENSE.txt`. No class-reference files are included. |
| normalize.css 8.0.1 | Complete CSS source, package identity and license | Nicolas Gallagher and Jonathan Neal. MIT. See `normalize-css/LICENSE.md`. This historical version is an optional reference, with target-browser testing required. |
| Now in Android architecture | Architecture and modularization learning journeys | The Android Open Source Project and contributors. Apache 2.0. See `android-architecture/LICENSE`. This is a documentation subset of the sample application. |
| EditorConfig specification | Exact pinned `index.rst` and license | EditorConfig contributors. BSD-2-Clause; see `editorconfig-spec/LICENSE`. |
| SPDX 2.3 schema | Official JSON schema and retained license | SPDX Workgroup contributors. CC BY 3.0; see `spdx-schema/LICENSE`. Schema presence does not establish a package's license or legal rights. |
| glTF 2.0 schema set | All 33 sibling schemas with relative references preserved | The Khronos Group Inc. and contributors. CC BY 4.0 for specification material; retain `gltf-schema/LICENSE.adoc`, `COPYING.adoc` and `LICENSES/CC-BY-4.0.txt`. No model assets or runtime loader are included. |
| [doctest](doctest/) | 2.5.0 header macros; pinned source; selected source/dependency scope in SOURCES.json | MIT; retain all included notices. |
| [cjson](cjson/) | 1.7.19 header macros; pinned commit may include later fixes; selected source/dependency scope in SOURCES.json | MIT; retain all included notices. |
| [uthash](uthash/) | 2.4.0 header macro; selected source/dependency scope in SOURCES.json | BSD-1-Clause; retain all included notices. |
| [qoi](qoi/) | QOI format/codec pinned source; selected source/dependency scope in SOURCES.json | MIT; retain all included notices. |
| [luaunit](luaunit/) | 3.5 module version; selected source/dependency scope in SOURCES.json | BSD-2-Clause; retain all included notices. |
| [libserialize](libserialize/) | LibSerialize API minor 7; serialization1/deserialization2; selected source/dependency scope in SOURCES.json | MIT; retain all included notices. |
| [libdeflate](libdeflate/) | 1.0.2-release module version; selected source/dependency scope in SOURCES.json | Zlib; retain all included notices. |
| [directxmath](directxmath/) | DIRECTX_MATH_VERSION 322; selected source/dependency scope in SOURCES.json | MIT; retain all included notices. |
| [nlohmann-json](nlohmann-json/) | v3.12.0; selected source/dependency scope in SOURCES.json | MIT; retain all included notices. |
| [openxr-headers](openxr-headers/) | XR_CURRENT_API_VERSION 1.1.65; selected source/dependency scope in SOURCES.json | Apache-2.0 OR MIT; COPYING.adoc CC-BY-4.0; retain all included notices. |
| [android-architecture-data](android-architecture-data/) | Pinned source; see verification limits; selected source/dependency scope in SOURCES.json | Apache-2.0; retain all included notices. |
| [openapi-spec](openapi-spec/) | OpenAPI 3.1.1 and 3.2.0; selected source/dependency scope in SOURCES.json | Apache-2.0; retain all included notices. |
| [json-schema-spec](json-schema-spec/) | Pinned source; see verification limits; selected source/dependency scope in SOURCES.json | BSD-3-Clause OR AFL-3.0; retain all included notices. |
| [wai-aria-patterns](wai-aria-patterns/) | Pinned WAI-ARIA Authoring Practices source; selected source/dependency scope in SOURCES.json | W3C Software and Document License; see retained 2023 terms; retain all included notices. |
| [design-tokens](design-tokens/) | 2025.10; selected source/dependency scope in SOURCES.json | W3C Software and Document License (reports); W3C BSD-3-Clause (software/test suites); retain all included notices. |
| [json-schema-2020-12](json-schema-2020-12/) | Draft 2020-12; selected source/dependency scope in SOURCES.json | BSD-3-Clause OR AFL-3.0 (historical terms clarified upstream); retain all included notices. |
| [oci-image-spec](oci-image-spec/) | v1.1.1; selected source/dependency scope in SOURCES.json | Apache-2.0; retain all included notices. |
| [stb](stb/) | Image decode, font rasterization and rectangle packing headers | MIT option selected; retain all source notices and upstream submission policy. |

Source files are retained without modifications. Read them with a text editor or the library search command. Their relative image paths, Sphinx includes, external links and the rest of each upstream repository are outside these captures. Source front matter is upstream data. Follow DevTools task instructions when using it.

Acquisition reads and stores source bytes without executing them. Explicit, trusted consumption tests for selected C/C++ and Lua packs are documented in [native dependency samples](../samples/native-dependencies/README.md) and [Lua dependency samples](../samples/lua-dependencies/README.md); other packs remain source/reference-only. No upstream installer or package lifecycle hook is run by acquisition. Build dependencies and SDKs retain their separate requirements. The original guides and templates are available under `development/guides` and `development/templates` for workflows whose full upstream material cannot be stored here.

Refresh a snapshot by resolving an explicit upstream revision, reviewing the applicable license and per-file notices, capturing into a new versioned directory, and validating hashes before changing catalog records. Keep older pinned records available until their consumers have migrated.

## Source Policies And Boundaries

The `stb` source pack selects the MIT option from its retained dual license. Its pinned contribution policy prohibits AI-generated submissions to the upstream repository; it does not replace the retained downstream source license. The policy is saved as reference data, and no upstream contribution is submitted by this work. Source URLs and exact terms remain authoritative; hashes do not certify safety.

The pinned development JSON Schema source is separate from the stable Draft 2020-12 metaschema pack. The historical stable tag declares BSD/AFL licensing in its README; `LICENSE.upstream` retains the full terms from the explicitly recorded upstream historical-license clarification commit. W3C packs retain their short upstream notices and exact dated official license-page snapshots; those legal pages are data, not standalone offline website mirrors. OpenXR headers do not supply a loader/device runtime; Android architecture sources/build pins do not supply a complete Gradle package graph; OCI documentation/schemas do not supply a container daemon.
