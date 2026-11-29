# PortableApps Plugin Sources And Original Implementations

The selected backend uses three source releases with explicit redistribution
grants and four original implementations. Read `portableapps-plugins.json` for
the source IDs, original file names and the old DLL identities. Actual compilation
and contract execution have separate receipts; this document is not a claim that
every historical plugin export or installer workflow has been reproduced.

| Plugin | Selected source and terms | Relationship to old bundled DLL |
| --- | --- | --- |
| UAC | Upstream 0.2.4c, retained zlib license; paired `UAC.nsh` | Explicit version upgrade. The old DLL is not claimed to match this release. Upstream marks this plugin deprecated. |
| ExecDos | Official PortableApps source snapshot dated 2011-01-18; explicit upstream zlib statement and full terms retained | The release's Unicode DLL matches the old bundled SHA-256 exactly. New builds compile source and the separately saved NSIS plugin API. |
| w7tbp | Upstream 20091109 source and build command; explicit author-published zlib declaration and full terms retained | The release DLL matches the old bundled SHA-256 exactly. |
| MoreInfo | Original DevTools MIT implementation | The declared product/company getters replace the old binary. This is not the old C port or a claim to implement every MoreInfo getter. |
| newtextreplace | Original DevTools MIT implementation and interface wrappers | Declared file replacement behavior is implemented and tested separately; unimplemented historical pointer/buffer APIs must not silently succeed. |
| registry | Original DevTools MIT implementation and interface wrappers | Declared registry operations are implemented and tested separately; no third-party source with an unclear grant was copied. |
| newadvsplash | Original DevTools MIT implementation | PAL's JPEG `show(duration,0,0,-1,/L,file)` and `stop`/`stop(/WAIT)` contracts have separate runtime checks. Audio, GIF decoding, fades and unrelated legacy exports are not implemented. The old GIF-derived code was not copied. |

The optional original Instructor TextReplace 1.5 source archive is also retained
as a zlib-licensed reference. Its author explicitly identified the NSIS license
in the original plugin thread. It is not the Gringoloco Unicode fork and is not
an implicit dependency or upstream source identity for the original MIT code.

## Source And Grant Decisions

The official PortableApps source directory contains historical snapshots whose
DLLs match MoreInfo, NewTextReplace, Registry, ExecDos and NewAdvSplash from the
saved tool releases. A matching hash establishes correspondence, not permission.
MoreInfo's freeware/use wording, the Gringoloco Unicode modifications, Registry's
source-only publication and NewAdvSplash's additional code did not supply a clear
redistribution grant in the inspected releases. Those source archives are not
added to the public payload selection. Original code replaces their required
contracts instead.

The author-maintained GBM source documentation describes Andy Key's original
code and later enhancements as public domain. That evidence alone would not
establish rights to unrelated NewAdvSplash additions. The original replacement
therefore does not copy either implementation.

Retained grant evidence names the actual author/publisher source and a short
grant excerpt. Full applicable terms accompany every acquired archive. No
publisher-provided independent checksums were available for these historical
ZIPs: local SHA-256, archive integrity, exact old-DLL matches where applicable
and actual build results remain separate evidence.

## Modified Backend ZIPs

The three `portableapps-launcher`, `portableapps-installer` and `nsis-portable`
payload IDs now identify explicitly modified backend ZIPs. They are not official
PAFs, signed vendor distributions or the original GUI generators.

`derivations/<id>.json` retains the entire original input record and a complete
member list with SHA-256, size, retained/excluded disposition and reason. The
selection was written before each ZIP was created. Every retained member keeps
its exact original bytes. `derive_portableapps.py` reproduces the selected ZIP
from an explicitly supplied original archive and a trusted inert extraction;
it never downloads, installs, launches an installer or loads plugin code.

The derivatives omit compiled Generator/Wizard/portable wrapper executables,
extracted installer bootstrap DLLs, unqualified addon binaries and uncertain
third-party include files. Original interface wrappers and newly built plugins
are supplied separately. GPL PortableApps backend source/assets, the known NSIS
command-line compiler and core UI resources, required core plugins and retained
notices remain. NSIS core source and compiler bootstrap inputs are separately
saved in the acquisition inventory.

The original input bytes remain private verification inputs, outside the public
payload selection. Existing Git history was not rewritten. Do not treat a
derived ZIP's hash as a publisher checksum or imply upstream endorsement.

## Verification Boundaries

Use the plugin module's documented offline build entry point and the platform
sample builder. Their execution receipts must establish actual exports, contract
results, source identities and zero-network isolation. Source/archive checks
alone do not establish live elevation, installer lifecycle, application runtime
portability, or compatibility with every PAL configuration.

Primary references:

- https://sourceforge.net/projects/portableapps/files/Source/NSIS/Plugins/
- https://nsis.sourceforge.io/UAC_plug-in
- https://nsis.sourceforge.io/ExecDos_plug-in
- https://nsis.sourceforge.io/TaskbarProgress_plug-in
- https://nsis-dev.github.io/NSIS-Forums/html/t-234814.html
- https://raw.githubusercontent.com/OS2World/APP-GRAPHICS-GBMV2/ba020e738986437941cffabaf96e067b73d7a4dc/gbm/doc/readme_gbm.txt
