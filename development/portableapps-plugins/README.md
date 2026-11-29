# Source-built PortableApps plugins

This original MIT build/test module supplies the plugin API surface consumed by
the saved PAL 2.2.9 and Installer 3.9.24. It targets Windows 10/11 x86 Unicode
launchers, including WOW64 hosts. It does not reproduce every historical plugin
API or establish installation, elevation, upgrades or runtime portability.

The reviewed source/grant decisions are in
[`../acquisitions/portableapps-plugins.json`](../acquisitions/portableapps-plugins.json).
UAC, ExecDos and taskbar progress are built from retained zlib-licensed sources.
MoreInfo's two version getters, PAL file replacement, PAL registry operations and
JPEG splash show/stop are original implementations. Ambiguous legacy binaries
and headers are absent from the sanitized saved build tools. Native Windows APIs
and the exact source-qualified NSIS SDK supply their platform boundary.

## Offline build

From the repository root, with PowerShell 7 and installed bootstrap Python:

```powershell
pwsh -NoProfile -File development/samples/Build-OfflineSamples.ps1 -WorkRoot C:/Build/New-Portable-Plugin-Check -Targets portableapps -AllowPluginWindows
```

The destination must be new. Preparation verifies the pinned archives, retained
license bytes and manifest before compiling or packaging. All seven plugin DLLs,
the original independent ABI harness, negative regression executables, PAL and
Installer are compiled within the existing zero-capability AppContainer. Builds
without `-AllowPluginWindows` leave the splash visual gate unrun. The switch
allows only the original brief test window; no installer or elevation is run.

The builder modifies only copied tools under its owned output. It retains the
unmodified source archives, actual patched/compiled source files, all notices,
source hashes and `MODIFICATIONS.json`. UAC is an explicit source-version upgrade
to 0.2.4c with its matching header. ExecDos's Unicode buffer byte allocations are
corrected; old UAC/taskbar source receives recorded modern compiler/SDK fixes.
No claim of bit-for-bit upstream binary reproduction is made.

## Evidence and consumed artifacts

The actual PAF and its packed PAL launcher are inertly extracted. Every deployed
noncore DLL must match the freshly built DLL identity. An independent project
loads the seven DLLs from that extracted artifact set and runs the declared ABI
contracts. Its receipt is `outputs/build/portableapps/plugin-build/verification.json`;
`results/offline.json` separately records zero network capabilities and complete
profile, process, ACL and drive-alias cleanup.

`PluginSources` and `PluginArchives` in the packed source sidecar retain the code
and grant evidence used for that build. Source retention is verified byte-for-byte
against the actual installer. This does not claim that rebuilding the entire
sidecar as a standalone project was tested. Core NSIS System/nsExec/nsDialogs
retain source and notices; rebuilding those three core DLLs is not claimed.

## Replacement contracts

- MoreInfo exports `GetProductName` and `GetCompanyName` using Win32 VERSIONINFO;
  missing resources have explicit errors and oversized results are refused.
- File replacement implements `_ReplaceInFile` and stateless `_Unload`. `/U=0`
  uses the actual Windows ANSI codepage, refuses unmappable substitutions, and
  preserves untouched bytes. `/U=1` handles UTF-16LE with ordinal case comparison.
  `/S`, `/C`, `/AI` and `/AO` preserve the PAL contract. Pointer modes are refused.
  A sibling temporary receives content and attributes before atomic replacement.
- Registry and splash API boundaries, ownership and native OS prerequisites are
  described in [RUNTIME-API.md](RUNTIME-API.md).

The small owned fixtures include Unicode resource properties, both file modes,
intentional errors, atomic failure injection and actual codepage 1252/65001
conversion checks without changing Windows locale. UAC elevation and taskbar
shell behavior are not invoked. Live registry access denied by AppContainer is
reported unavailable and requires a separately scoped original-only host test;
it is never counted as a passing live registry check.

Legacy unknown-license plugin execution is not part of the public harness.
Private diagnostic failures are not successful baseline or parity evidence.
