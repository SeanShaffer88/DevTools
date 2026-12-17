# PAF shared tooling — developer notes

Date: 2026-12-08 study, applied 2026-12-10 to 2026-12-11.
Full study: `~/workspace/paf-root-cause/REPORT.md`.

## Root cause

- Every project hand-rolled its own `build-paf.ps1`.
- A fix landed in one repo only.
- The next project hit the same trap.
- The aitools PAF tools were stale and unsafe as-is.
- They target Format 3.8.
- The current Format is 3.9.

## The shared tools

- DevTools main `34ad1cc` holds the shared tools.
- `tools/check-package.py` checks a package in release mode.
- `tools/build-paf.ps1` builds the `.paf.exe`.
- `tools/tools-manifest.json` pins the tool versions.
- The manifest pins Installer 3.9.26 and Launcher Generator 2.2.9.
- The study sits in DevTools as `docs/24-paf-failure-root-cause-and-shared-tooling.md`.
- aitools PAF files are deprecated at aitools main `04f3378`.
- Every project adopts the shared tools at its next release.
- Per-project config only.
- Hand-rolled build scripts are retired.

## House rules

- Never invent INI keys.
- `[Format] Version` is 3.9.
- `PackageVersion` has exactly four numeric parts.
- The package folder is `AppNamePortable`.
- Binaries go in `App\`.
- Data goes in `Data\`.
- Sources go in `Other\Source\`.
- The app leaves no trace on exit.

## Traps from the study

- The PA.c Installer wizard deletes tree-side bitmaps.
- Check `$PLUGINSDIR\modern-wizard.bmp` in the built file.
- Never check `Other\Source\` paths for the banner.
- The installer icon and the launcher icon must match the program icon.
- The PAF installer needs a custom left-side banner image.
- The banner must be proven compiled in, by hash.
- A portable is a real `.paf.exe`.
- A plain zip is not a portable.

## Release shape

- Setup.exe plus `AppNamePortable_<ver>.paf.exe` plus SHA256SUMS.txt.
- Project exceptions exist.
- CtxDrop ships Setup plus PAF plus mcpb, with no SHA256SUMS.
- BuffRadar and VeloEdit keep their established shapes.
- Read back and hash-verify every release asset.
