# Offline Native Dependency Kit

This original MIT consumer exercises five pinned source libraries: doctest (test
runner), cJSON (C JSON), nlohmann/json (C++ JSON), uthash (hash tables), and QOI
(lossless image encoding). Their complete retained source packs and notices are
packaged, with exact revisions and per-file identities, into `native.zip`.

The consumer project is separate from that ZIP: it extracts the kit into a new
directory and compiles against those extracted paths. It does not include the
repository's vendor directories or restore packages. Sources and their licenses
remain unchanged. Read `development/vendor/SOURCES.json` before distribution.
The original fixture uses [MIT](../LICENSE); library terms remain separate.

## Reproduce With Saved Tools

Windows, PowerShell 7 and an installed Python 3.10+ standard library are bootstrap
requirements. Choose a new absolute directory outside DevTools whose parent exists:

```powershell
pwsh -NoProfile -File development/samples/Build-DependencyKits.ps1 -WorkRoot C:/Build/DependencyKits
```

Preparation verifies and extracts the saved Node 26.13.1, Zig 0.17.1, Lua 5.1.5
and Python embeddable archives. It copies reviewed source data, then runs ZIP
creation, extraction, compilation and consumers in a zero-capability Windows
AppContainer. Source trees are read-only; outputs/caches/temp data stay in the
new root. The runner records token capability count, job termination, ACL/profile
cleanup, commands, exit codes, stdout/stderr, artifact sizes and SHA-256 values.

Actual compiler arguments are retained in `outputs/verification.json`: C source
uses `zig cc -O1 -c`; C++ uses `zig c++ -std=c++17 -O1` and explicit kit include
paths. The positive doctest run must execute at least 15 assertions. A second run
must execute the intentional failed assertion and return 1. QOI input is an
original four-pixel RGBA fixture; buffers and cJSON trees are freed explicitly.

`CMakeLists.txt` supplies a conventional alternative with an explicit extracted
`KIT_ROOT`, no downloads and two CTest entries. The standalone saved-Zig runner is
the verified interface; CMake execution is not implied by the configuration file.

## Export A Reviewed Source Pack

```text
python development/tools/resource_bundle.py --sources doctest cjson uthash qoi nlohmann-json --output C:/Build/native.zip
```

This bounded standard-library exporter reads selected `SOURCES.json` records,
requires retained notices, verifies every file identity and refuses overwrite,
links, path escapes and Windows aliases. Limits: 32 packs, 512 source files,
1 MiB per file and 32 MiB cumulative uncompressed source/metadata. It performs
no network access, installation or code execution. Its ZIP metadata and ordering
are deterministic. The isolated runner invokes this same tool using saved Python.

The sibling [Lua consumer](../lua-dependencies/README.md) is tested by the same
entrypoint. These small fixtures do not certify third-party library security,
arbitrary input safety, performance, other architectures or a full Windows SDK.
Output binaries are local verification artifacts, not release assets.
