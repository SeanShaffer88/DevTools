# Offline development library

For previous-project fixes, test gaps, packaging traps and case studies, start with the [project developer notes](project-notes/README.md). Existing domain notes remain authoritative for their respective workflows.

For a project that requires Simplified Technical English, copy the [ASD-STE100 project kit](templates/asd-ste100/README.md) into that project. The kit does not activate the rule in DevTools.

(resources/README.md) adds consumable environment,
container, testing/security, release, data, configuration, design, compatibility,
localization/accessibility, governance and maintenance templates. Its
[coverage map](resources/coverage.json) records 27 categories across ten domains,
including explicit partial, restricted and unverified requirements. Validate it
with `python development/tools/resource_coverage.py` using Python 3.11+.
The library also retains official pinned EditorConfig, SPDX and glTF schema
snapshots with upstream terms in `vendor/SOURCES.json`. Containers are static
templates; base images and licensed SDKs are not silently supplied.

For a real offline physics fixture use the
[Godot physics sample](samples/godot-physics/README.md). Its recorded headless
checks do not establish graphical, device or advanced-addon behavior.

Original guides and inert examples cover Windows, Android apps/games, websites,
PC games, userscripts, userstyles and dependencies. Catalog entries distinguish
original material, pinned vendored references, reference-only pointers and resources
partial or restricted acquisition coverage. Static examples and source snapshots are not verified applications.

Use installed Python 3.10 or newer; no packages, network, services or background work:

```text
python development/tools/library.py audit --root .
python development/tools/library.py search "cancellation" --domain windows --limit 5
python development/tools/library.py plan --domain android-games
python -m unittest discover -s development/tests -v
```

Commands emit JSON by default (`--format text` uses readable Unicode JSON).
Exit codes: 0 completed/pass, 2 audit findings, 125 setup/invalid catalog.
Argparse usage errors return 2. `audit --write-manifest` explicitly refreshes the
reviewed catalog's file hashes and sizes in `development/manifest.json`; ordinary
audit verifies it without writing. Review intended content changes before refreshing.
The manifest's `catalogSha256` covers seed bytes, optional vendor catalog bytes and
vendor SOURCES bytes joined with newlines in that order; vendor license/source file
identities are verified against SOURCES as well as catalogued resource hashes.
Manifest `identityEncoding` is `utf8-lf` for reference-only canonical documents:
their UTF-8 text has CRLF/CR normalized to LF before size/hash calculation, so Git
checkout EOL settings do not invalidate identical content. Original/vendored entries
use `raw-bytes`; read budgets always count actual bytes read.
Reference-only documents must be valid UTF-8; malformed text is a setup error.

Only catalog-listed local files are read. Limits: 512 entries, 1 MiB per file,
16 MiB cumulative input, search result limit 1–50, query at most 512 characters.
Symlinks/reparse points and path escapes are rejected. Metadata source URLs are
HTTPS without credentials and never fetched. Do not place secrets in curated docs.
Concurrent untrusted mutation of the repository is outside this offline tool's
contract; use a trusted, stable checkout.

Planning lists guides/examples/references and explicit missing optional resources.
It does not install dependencies or execute examples. Upstream source and license
metadata must be checked before adapting or distributing third-party material.
Original library content uses [MIT](LICENSE); `vendor/` retains upstream terms.

## Acquired dependencies and original substitutes

See [acquisitions/README.md](acquisitions/README.md) and its 19 per-recipe reports
for the exact redistributable payloads, retained licenses, source identities and
remaining requirements. Binary archives/chunks use a separate streaming verifier
and are never decoded by the bounded text search. Original contracts and local
service fakes cover feasible restricted-toolchain workflows without claiming
vendor API compatibility.

```text
python development/acquisitions/verify.py verify
python -m unittest discover -s development/acquisitions/tests -v
```

No SDK installation, third-party execution, device/browser check or arbitrary
project offline build is implied.

## Consumable Libraries, Media And Local Examples

The [vendor map](vendor/README.md) records exact licensed source subsets, including
C/C++ and Lua dependencies, API/schema standards and accessibility patterns.
[Packed native/Lua consumers](samples/native-dependencies/README.md) build from
exported and independently extracted source ZIPs; no package restore is used.
The [source-kit exporter](tools/resource_bundle.py) preserves identities/notices
and refuses overwrite, links and Windows path aliases.

Use the [original media](starter-assets/README.md) for blockouts/UI and its
[Godot consumer](samples/asset-import/README.md) for actual import assertions.
The [file-openable web example](examples/accessible-web/README.md) and
[localization checker](tools/localization.py) demonstrate four local dictionaries,
safe text and simple placeholder parity. The [minimal OCI layout](container-images/README.md)
contains original Linux/amd64 code, not a Windows or distribution base image;
its runtime validation has a separate explicit gate. Read each resource's actual
limits before adapting it.

## Offline compiler and package consumers

The [selected package graphs](acquisitions/PACKAGE-GRAPHS.md) supply Windows x64
TypeScript 7.0.2, the complete selected Ajv 8.20.0 runtime graph and a pytest 9.2.0
pure-Python wheelhouse with matching source. The [consumer sample](samples/package-consumers/README.md)
compiles typed code, validates JSON Schema fixtures and checks real test-runner
failures using the saved runtimes. Exact execution evidence is separate from
passive archive verification. Private SDKs, arbitrary dependencies and other
platform compiler packages remain explicit gaps.

## PortableApps Plugin Sources

The [plugin source and license guide](acquisitions/PORTABLEAPPS-PLUGIN-SOURCES.md)
records three reviewed source releases, four original MIT implementations and
the exact source-qualified backend ZIP selection. The original contracts target
Windows 10/11 Unicode x86 calls; they do not reproduce every historical plugin
API. Actual compilation, ABI/runtime behavior, installer lifecycle and elevation
are separate verification gates. Original input identities are retained; prior
Git history containing the old PAF inputs was not rewritten.

## Blender and Unity

The [DCC resource pack](dcc-resources/README.md) supplies matching Blender 5.2.5
GPL API/templates and source, adapted manual prose, MIT Unity SDK references and
original packaged samples. Recorded Blender 5.3.0 Windows x64 checks cover extension
installation, undo/redo, CPU rendering, OBJ round-trip and scene reopen. A separate
RTX 5050 CUDA render and original cube glTF/GLB round-trip also passed. Recorded
Unity 6000.6.11f1 Windows x64 checks cover compilation, shader rendering, Mixer DSP
and player build/run. The [realtime audio gate](dcc-resources/editor-integration/REALTIME-AUDIO.md)
separately covers selected audio-path routing and DSP-core timing budgets.

Physical audibility is user-confirmed for one Soundcore Boom 2 playback. Acoustic
latency remains on hold with no ETA or accepted estimate. Other engine versions,
broad GPU/device coverage and full external dependency graphs remain unverified;
see the [compatibility record](dcc-resources/compatibility.json).

## Verification ledger

[Verification status](VERIFICATION-STATUS.md) separates actual selected runtime checks,
reused baseline evidence, pending toolchain receipts and remaining equipment,
service, license and project-graph requirements. It is not an all-version or
universal dependency guarantee.

## Translation tasks

Use the [offline translation pack](translation/README.md) for UI strings, documents,
Markdown and subtitles: briefs, glossary, memory/interchange examples and bounded CSV
QA. Structural checks remain separate from linguistic review and actual rendering.
