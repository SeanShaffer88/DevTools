# 24 — PAF Failure Root Cause and the Shared Tooling

Why the portable versions kept failing, and the shared tools that
end the repeat cycle. This doc files the root-cause study of
2026-12-08 and names the tools built from it. Read it before the
next `.paf.exe` release on any project.

## The verdict

The failures were not a knowledge problem. The knowledge exists in
this library, and most of it is good. The failures were a wiring
problem. The checks lived in prose and in one validator that no
build ran, and each project built with its own private copy of the
same build script. A trap fired in one project, the fix landed in
that project's script, the lesson landed here as prose, and the
next project met the same trap again.

The study sampled the build scripts in the project trees. It found
a separate hand-written `build-paf.ps1` in Sift, CtxDrop,
ArenaDesktop, MuseDesktop, Snipit, Purgeon, and Calcvert. No two
sampled copies are the same file. No sampled build script or CI
workflow called this library's `check-package.py` or the aitools
validator. Two scripts cited these docs in comments. The knowledge
was read. The tool was not run.

## The eleven failure classes

1. **The wizard strips tree-side branding.** The installer uses
   the branding files in its builder slot, then deletes the source
   files from the finished `.paf.exe`. A banner placed loose in
   the package tree does not survive, and a check that looks for
   the banner source inside the built file always fails. The
   right check hashes the compiled
   `$PLUGINSDIR\modern-wizard.bmp`. Bit AppWrap first, then
   Snipit, Purgeon, MuseDesktop, and ArenaDesktop (docs/21,
   docs/22).
2. **A missing tree piece hangs the unattended build.** The
   wizard logs an error for every missing tree piece, and any
   logged error stops unattended mode from exiting. `help.html`
   and the `appicon_16.png` / `appicon_32.png` frames are the
   pieces that bit. Bit CtxDrop, CrimsonInstall, and
   ArenaDesktop.
3. **`appinfo.ini` spelling and casing faults.** `Type=` with the
   wrong value, `AppId=` for `AppID=`. The tools match keys as
   written and fail silently or late. Bit CtxDrop and
   ArenaDesktop.
4. **The build expects a launcher that was never generated.** The
   PAL launcher is a build output, not a source file. A script
   that treats it as a source file fails on a clean checkout, in
   the release workflow. Bit ArenaDesktop.
5. **User data sits where upgrades or the host delete it.** Data
   beside the exe sits in `App\` ground, and upgrades replace
   `App\`. A store left in `%LOCALAPPDATA%` does not travel. Bit
   ArenaDesktop and MuseDesktop. This class shrinks only with a
   per-app store trace at dispatch; no packaging check sees an
   app's writes.
6. **Windows path semantics differ from Linux path semantics.**
   Folder casing (`data` for `Data`) and drive-relative paths
   pass on Linux and fail on Windows. Local green proves nothing
   for this class. Bit Snipit and ArenaDesktop.
7. **The installer tool drifts or arrives broken.** "Latest"
   moves. A download source served an HTML page in place of the
   installer, then a 403 to CI runners. Bit ListPad and Sift.
   AppWrap set the good pattern: pin the version and verify the
   package by hash.
8. **The silent-install assumption.** The generated installer
   discards `/S`. A direct launch opens the wizard and waits.
   Silent operation happens under the PortableApps Platform only.
   Test and release steps must take the payload by inert
   extraction, never by driving the `.paf.exe`. Bit Purgeon.
9. **The read-back check looks in the wrong place.** Preflights
   looked for the banner and icon under `Other\Source\` inside
   the built file. The generated installer never ships that tree.
   This is class 1 seen from the check side, and it came from
   re-writing the check per project. Bit CtxDrop and
   MuseDesktop.
10. **The builder output name differs from the expected name.**
    For a single-language build the wizard appends the language
    name: `CalcvertPortable_0.1.0_English.paf.exe`, not
    `CalcvertPortable_0.1.0.paf.exe`. The script asserted one
    exact name and the release run failed on a good build. No
    doc, checklist, or tool covered this rule before this doc;
    the rule now stands in docs/02 and in the preflight.
11. **The failure fires at release time, not at build time.** The
    projects that failed had no proof build of the real
    `.paf.exe` on the pull request. The first full run of the
    packager was the release run. Bit ArenaDesktop, Purgeon, and
    CtxDrop. Snipit and CtxDrop already proof-build on the PR;
    this doc makes that the standard.

## Why the "check the libraries first" rule did not stop them

1. **Time order.** The PAF-only rule and the research rule landed
   on 2026-12-08, the same day as the release wave that produced
   most of the failures. Docs/21 and docs/22 were written from
   those failures. The library can only prevent the second wave,
   and the second wave hit class 10, which the library did not
   cover.
2. **The rule named sources, not steps.** No brief, checklist run,
   or build log proved the check happened. A rule with no artifact
   is a hope.
3. **The tools were not wired into any build.** A validator that
   no build calls is documentation with a `.py` suffix.
4. **The two libraries disagreed.** The aitools PAF tools target
   Format 3.8; the Format is 3.9. Its validator required keys the
   Format does not carry, its launcher-init wrote untested
   `DirectoryMoveOK=yes` / `SupportsUNC=yes` defaults, and its
   pack script made a zip — a shape the PAF-only rule bans. A
   worker who used aitools first got weaker and partly wrong
   tooling. The aitools PAF tools are now deprecated and point
   here (see the last section).
5. **The fix form was prose, per project.** Each fresh-context
   builder had to read a paragraph and re-implement the check
   under release pressure. Each re-implementation was a new
   chance to miss a step. Class 9 is a re-implementation error of
   exactly this kind.

## The shared tooling

Three artifacts in [`tools/`](../tools/) carry the fixes once, in
one place.

### `tools/check-package.py` — the shared preflight

One validator for every project. It keeps every tree check it had
and adds:

- **Release mode (`--release`).** The gaps that hang or break a
  build fail with a non-zero exit: missing `help.html`, missing
  `appicon.ico`, missing `appicon_16.png` / `appicon_32.png`
  frames, a pin that differs from the manifest, and a
  language-suffixed output name. In normal mode the same items
  are warnings. Kills classes 2 and 3.
- **Output-name check (`--check-output`).** The built file's name
  must be the documented `<AppID>_<DisplayVersion>.paf.exe` (or
  the `_online` form). A language suffix is detected, and
  `--rename-output` renames the file to the documented name. Any
  other name fails. Kills class 10.
- **Pin checks (`--installer-version`, `--installer-sha256`,
  `--launcher-version`).** The project's pins are compared
  against `tools-manifest.json`. A mismatch fails release mode.
  Kills class 7.
- **Read-back check (`--check-built`, `--check-extracted`).** The
  only approved way to call a portable verified. The built file
  extracts under 7-Zip; the compiled
  `$PLUGINSDIR\modern-wizard.bmp` hash equals the source banner
  hash; the PE icon frames match the payload's `appicon.ico`;
  and `installer.ini` keeps `Data` (`RemoveDataDirectory` is not
  `true`, or the file is absent and the docs/02 default holds).
  Kills classes 1 and 9.

### `tools/build-paf.ps1` — the shared build

One build script for every project, with per-project config only:
package folder, installer folder, banner, icon. It checks the
installer tool against the manifest pin, runs the preflight in
release mode before the builder starts, generates the launcher
when a generator folder is given (it never expects a committed
launcher), brands a temp copy of the installer in the builder
slot with hash checks, builds with a time cap, normalizes the
output name through the preflight, and runs the read-back check
on the built file. Kills classes 1, 4, 9, and 10.

### `tools/tools-manifest.json` — the pinned-tool record

One file records the current PortableApps.com Installer version +
package SHA-256 and the Launcher Generator version. Projects pin
Installer 3.9.26 today, with the package SHA-256 AppWrap recorded
(docs/22 section 8). One update to this file moves every project.
Docs/11 points at this file, so the doc and the pins agree.

## How a project adopts the tooling

1. **Fetch at a pinned commit.** The build fetches
   `check-package.py`, `build-paf.ps1`, and `tools-manifest.json`
   from a pinned DevTools commit, or vendors copies with their
   hashes recorded. No project edits its copy.
2. **Name the docs at dispatch.** The task brief names the
   DevTools docs read (this doc, docs/21, docs/22, doc 17, both
   checklists) and the shared preflight command the build will
   run. No line, no dispatch. The first progress update names
   the docs read.
3. **Run the preflight in release mode in the build.** The build
   does not start on a tree the preflight rejects, and it passes
   its installer and launcher pins for the manifest check.
4. **Proof-build on every pull request.** CI builds the real
   `.paf.exe` on the PR — the Snipit and CtxDrop pattern, made
   standard — and runs the read-back check on the result. The
   release run is then a repeat of a proven build, not the first
   run. Kills class 11 and gives class 6 a Windows-side proof.
5. **Verify by read-back only.** A portable is called verified
   only when the read-back check passes on the built file.
   Inert extraction is the only test route for the built file;
   no step drives the `.paf.exe` and waits (class 8).

**Launcher-less packages.** A package with no PAL launcher — the
app cleans up after itself and `[Control] Start` names the payload
exe directly, as Snipit does — passes `-NoLauncher` to the shared
build (`--no-launcher` to the preflight). The preflight then checks
`Start` names a file that exists in the tree and skips the
`App\AppInfo\Launcher` directory check. Without the flag the
preflight requires `Start=<AppID>.exe` and the Launcher directory:
that is the launcher convention, not the Format. Snipit, the first
launcher-less adopter, caught the gap in its PR proof build
on 2026-12-08 — and caught a second half of it the same night:
the output-name check runs in `--release` mode, so it re-runs the
tree check, and the flag must reach that call too. A launcher-less
flag that reaches only the preflight passes step 2 and fails step 6
with the same two lines. The read-back check (`--check-built`)
needs no flag: it checks the compiled banner and the built
installer.ini only, never the tree shape.
(2026-12-08).

Per-project adoption is a separate step per project. This doc and
the tools change no project repo by themselves.

## The aitools PAF tools are retired

The aitools copies (`tools/portableapps/`,
`harnesses/portableapps/`, `docs/PORTABLEAPPS.md`) carry a
deprecation notice dated 2026-12-08. They target Format 3.8 and
must not be used for new packages. The one rule set is Format 3.9,
in this folder: `check-package.py`, `build-paf.ps1`, and
`tools-manifest.json`.

## Verification status

Verified locally on 2026-12-08, on this library's own fixtures:
a complete tree passes release mode; a tree with no `help.html`
fails release mode and passes normal mode with a warning; a
language-suffixed output name is caught and renamed; a wrong
installer pin fails release mode; the read-back check passes a
sound built tree and fails a wrong banner hash and a
`RemoveDataDirectory=true` rule; the PE icon reader matches a
real program's embedded icon against an `.ico` built from it.

**Unverified:** the Windows run of `build-paf.ps1` itself —
driving the Launcher Generator and the Installer wizard is a
Windows step, and no project CI has run this script yet. The
first project that adopts it proves it on its PR proof build.
Interactive install and upgrade behaviour of any package built
with it stays **Unverified** until a person or a Windows CI runs
the installed copy.
