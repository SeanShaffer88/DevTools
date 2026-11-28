# Offline package graphs

`package-graphs.json` pins two small, complete **selected runtime graphs** for
the saved Windows x64 Node 26.13.1 and Python 3.15.2 resources. It records archive
IDs, versions, actual published requirements and platform selectors. It does not
claim that arbitrary projects, upstream developer environments or other target
platforms are complete. The payloads belong to the streaming acquisition inventory,
not the bounded text-search catalog.

## Saved resources

| Graph | Pinned resources | Useful offline operation |
| --- | --- | --- |
| TypeScript | `typescript` 7.0.2 and `@typescript/typescript-win32-x64` 7.0.2 | Compile original typed project sources using the real Windows compiler |
| JSON Schema | Ajv 8.20.0, fast-uri 3.1.0, fast-deep-equal 3.1.3, json-schema-traverse 1.0.0, require-from-string 2.0.2 | Validate original positive/negative JSON Schema 2020-12 fixtures |
| Python testing | pytest 9.2.0, colorama 0.4.6, iniconfig 2.3.1, packaging 26.3, pluggy 1.7.0, Pygments 2.21.0 | Run original Python tests and confirm deliberate failures are reported |

The Python graph contains all runtime requirements active for Windows Python
3.15. Development extras and the `exceptiongroup`/`tomli` dependencies conditional
on Python below 3.11 are excluded. The existing packaging 26.3 wheel and matching
source satisfy pytest's minimum version and are reused unchanged. All selected
wheels are platform-independent pure Python. The consumer unpacks them into an
application-private directory and explicitly extends its own import path. This
follows the embeddable runtime's application-vendoring model; it does not install
pip, modify the saved interpreter, or claim pip-managed embeddable Python support.

TypeScript's foreign-platform optional packages are recorded but excluded from
this Windows x64 selection. The native compiler and declaration libraries are
both supplied. Exact registry metadata for the other 19 optional platform packages
is retained so npm can validate a complete lockfile while omitting those binaries.
Other platforms require their matching native package.

## Provenance and redistribution

Unmodified npm tarballs retain their LICENSE, component notices and package
sources. Each registry SHA-512 integrity value was checked against downloaded
bytes. Exact registry metadata, including any publisher signatures, is retained;
signatures were **not** independently cryptographically verified. PyPI SHA-256
values were checked for every new wheel and matching source distribution.
These are publisher-index identity checks, not a malware or security certificate.

MIT, Apache and BSD grants permit redistribution with the applicable copyright,
license, disclaimer and notice requirements. The archives and separately indexed
notices retain those terms. TypeScript includes declaration material under
Unicode, W3C and CC BY terms and native compiler components under permissive
licenses; its complete notices remain unchanged. Supplemental exact Go runtime
and module LICENSE/PATENTS are retained alongside the Windows compiler because
its notice abbreviates some Go module grants. No upstream files were modified.

The matching TypeScript compiler source revision is
`2bd066d87f5bafd315be9f40889d0a60b9e58e0b` in **microsoft/typescript-go**.
Both npm packages record that gitHead, although their repository field points to
microsoft/TypeScript, where that commit is absent. The full selected source ZIP
is saved with its own SHA-256. GitHub supplied no independent publisher checksum
for that ZIP. Source submodules and the Go/compiler bootstrap dependency graph
are not included; reproducing the vendor compiler from source is unverified.

The Windows .NET SDK is still excluded. Microsoft's current
[Windows component guidance](https://github.com/dotnet/core/blob/main/license-information-windows.md)
and [.NET Library License](https://dotnet.microsoft.com/en-us/dotnet_library_license.htm)
place conditions on standalone redistribution. Saving MIT SDK source or library
packages does not grant standalone distribution rights to restricted binaries.

## Verification

Run the package consumer described in
[`../samples/package-consumers/README.md`](../samples/package-consumers/README.md).
Its receipt records the actual runtime commands, negative controls, output hashes
and network-denied execution. Preparation may reconstruct/extract local resources;
the verification commands must run with empty private caches and no network.

`python development/acquisitions/verify.py verify` checks local archive bytes and
contents without installing or running them. Offline consumers and their tests
are separate from that passive archive gate. Neither check proves all upstream
tests, every JSON Schema vocabulary, package-manager compatibility, native ABI
extensions or future package versions.
