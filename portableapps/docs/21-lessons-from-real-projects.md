# 21 — Lessons From Real Projects

What actually went wrong when real programs were packaged as
`.paf.exe`, and what fixed it. Docs 01–20 say how the format works.
This page is the field record: every lesson below was paid for with
a failed build, a broken release, or a stalled one, during the
December 2026 move to PAF-only portables.

Read this before packaging a real app. Most of these traps are not
in the official documentation, and several of them look like success
until the package is built on Windows or upgraded in place.

## The traps that kept recurring

Five problems showed up in project after project. They are listed
here once; the per-project sections below show where each one bit.

1. **The installer wizard strips branding sources.** The wizard uses
   `Other\Source\PortableApps.comInstaller.bmp` and
   `Other\Source\PortableApps.comInstaller.ico` to brand the
   installer while it builds, then removes those source files from
   the finished `.paf.exe`. Any check that looks for them inside the
   built package will fail, and any branding file placed loose in
   the package tree is deleted before compiling. First seen in
   AppWrap; hit again in Snipit, MuseDesktop, and ArenaDesktop.
2. **The launcher is generated, never committed.** The PAL launcher
   `.exe` is an output of the Launcher Generator. A build script
   that expects it in the tree fails on a clean checkout. Generate
   it in CI with the pinned generator. Learned in ArenaDesktop.
3. **Windows path semantics are not Linux path semantics.**
   Drive-relative paths (`\AppNamePortable\Data`) and folder casing
   (`data` vs `Data`) behave differently on Windows. Code and tests
   for both passed on Linux and failed on Windows. Learned in
   ArenaDesktop and Snipit.
4. **Upgrades wipe `App\`.** Everything user-owned must live in
   `Data\` at the package root. A data folder that sits beside the
   exe in `App\` territory is deleted by the first upgrade.
   Learned in ArenaDesktop.
5. **"Portable" that still writes to `%LOCALAPPDATA%` is not
   portable.** Check every store the app writes — settings, browser
   profiles, caches, trust keys — not just the obvious one.
   Learned in MuseDesktop.

## CrimsonInstall (the PAF builder several projects use)

- The PortableApps.com Installer only builds unattended from a
  **complete** app tree. Early `paf-tree` output missed entries,
  and builds failed or hung with no useful message.
- Fix (v0.8.1): the tree output was completed, the installer invoke
  got a 10-minute cap, and a failed build now **names the missing
  tree entries**. A PAF build error that does not say what is
  missing costs hours; make the builder list what it wanted.
- ListPad v0.1.2 was the end-to-end proof that this route works.

## ListPad (first shipped proof, December 2026)

- Downloading the PortableApps.com Installer from SourceForge is
  unreliable: it served an HTML page instead of the installer, and
  later returned 403 to GitHub-hosted CI runners. **Vendor the
  pinned installer into the repo and verify it by hash** before
  use. Never download it fresh at build time.
- The installer wizard hangs on headless CI. One run had to be
  cancelled. Never drive the wizard interactively in CI; use the
  unattended route from a complete tree.
- v0.1.1 shipped without a `.paf.exe` because the PAF route was not
  ready; v0.1.2 shipped the real package once the builder fix
  landed. Shipping without the portable is a decision to state out
  loud, not a silent omission.

## Sift (v1.9.0)

- First release in the new shape — Setup.exe +
  `SiftPortable_1.9.0.paf.exe` + SHA256SUMS.txt — built with
  PortableApps.com Installer 3.9.24 **pinned** in the build script.
- Lesson: pin the installer version. "Latest" moves, and a moved
  installer changes the package under you.

## AppWrap (November–December 2026)

- First sighting of the bitmap trap: the official Installer 3.9.24
  wizard deletes package-side bitmaps, so a sidebar image placed
  in the package tree does not survive into the built installer.
- Branding belongs in the installer's own branding slot in the
  builder tree, not in loose files inside the package. This one
  observation would have saved three later projects a failed
  build each.
- The v1.3.0 release added a custom Rust portable launcher, native
  descendant-cleanup fixture, readable Windows version metadata,
  and an end-to-end PAF build with Installer 3.9.26. The detailed
  field notes and reusable preflight are in
  [docs/22-appwrap-portable-launcher-lessons.md](22-appwrap-portable-launcher-lessons.md).

## MuseDesktop (v2.6.0, December 2026)

- Portable mode was not portable: settings moved beside the exe,
  but the WebView2 profile root was hardcoded to
  `%LOCALAPPDATA%`, so the user's sign-in did not travel with the
  package. Fix: the profile root follows portable mode; installed
  mode is untouched. Audit every store the app writes.
- The in-app updater only ever downloads Setup.exe and
  SHA256SUMS.txt — it never used the portable zip. Two lessons:
  swapping zip for `.paf.exe` breaks nothing in an updater with
  that contract (verify the contract per app; do not assume), and
  portable mode must never offer the Setup installer. Portable
  gets a notify-only prompt at launch that offers the new
  `.paf.exe`, with `Data` preserved. PAL itself cannot check for
  updates; the app has to do it.
- The first PAF preflight checked the wrong place. It looked
  inside the built `.paf.exe` for the banner and icon source files
  and failed CI, because the wizard strips those sources out of
  the finished package (trap 1). The correct checks:
  - banner and icon present in the builder's branding slot
    **before** the build;
  - the finished `.paf.exe` itself carries the program icon;
  - the banner really compiled in: it lands in the built
    installer as `$PLUGINSDIR\modern-wizard.bmp`, and the
    preflight compares that file's hash against the source
    banner. Byte-identical is proof; presence in the tree is not.
- CI step errors are not visible through the API (job logs need a
  signed-in session). When a packaging step fails with no visible
  log, read the log signed-in before guessing at the cause.

## ArenaDesktop (v0.24.0, December 2026)

- The mirror image of MuseDesktop: portable mode already carried
  its WebView2 profiles under the data root, so sign-in travelled.
  The blocker was layout. The existing `data\` folder beside the
  exe sits in what the format treats as `App\` territory, and
  upgrades wipe `App\` — the first upgrade would have deleted the
  user's data. Fix: app-side detection of the PAF layout, with the
  data root at `Data\` in the package root. An environment-variable
  home override also resolved as "not portable" and had to be
  reconciled with the layout detection.
- Release workflow failed **after** the merge: the build script
  required a committed launcher exe that does not exist in the
  repo (trap 2). Fix, following MuseDesktop's route: generate the
  launcher in CI with the pinned Launcher Generator (PAL 2.2.9).
  A packaging failure that only fires in the release workflow is
  found too late; compile the real `.paf.exe` on the PR.
- Test bug from path semantics (trap 3): a layout test expected
  the drive-relative path `\ArenaDesktopPortable\Data`; the code
  correctly returned the fully-qualified
  `D:\ArenaDesktopPortable\Data`. It passed locally because Linux
  treats the root-relative path differently. It was a test bug,
  not a product bug — but only Windows CI could show that.
- Tag minting with no API tool for tags: publish a placeholder
  release to create the tag, delete the empty release (the tag
  stays), then let the tag-triggered workflow build and publish
  the real release.

## Snipit (December 2026)

- CI compiles the real `.paf.exe` on the pull request, in the
  publish job, so the PAF build was proven before any release
  depended on it. Do this on every project.
- A real Windows-only bug (trap 3, casing form): the portable data
  lookup guessed the folder's casing (`data` vs the real `Data`).
  That works on a case-sensitive Linux filesystem and breaks on
  Windows. Fix: return the actual on-disk folder name. Local green
  proved nothing; Windows CI caught it.
- Banner honesty: it is source-verified that the wizard deletes
  tree-side bitmaps before compiling, so a banner placed only in
  the tree may never display. Snipit's compiled banner display is
  **Unverified**. MuseDesktop's hash check on the compiled
  `modern-wizard.bmp` is the way to turn that into proof.
- Portable mode done right, for reference: PAL tree built by
  CrimsonInstall `paf-tree`, `Data` preserved on upgrade, the
  DPAPI trust-key file lives in `Data`, the registry is left alone
  in portable mode, and installer and launcher icons are
  byte-identical to the app icon.
- When local clones are unusable (here, a security flag on the
  repo tree), edits can go through the web editor and connector
  with Windows CI as the only gate. It works, but it is slow —
  the CI gate has to be complete when it is the only gate.

## Purgeon (v1.6.4, in flight)

- Retrofitting PAF mid-release stalls the release. The
  version-bump PR was already open when the PAF-only rule landed,
  so the release paused, the tag stayed held, and the conversion
  ran as long-running uncommitted local work. **Convert the
  portable first, then cut the release.** A release opened on the
  old shape will be overtaken by its own conversion.
- A progress note claimed the release PR had merged; the live API
  showed it still open. Verify merge state live before reporting
  it — notes and pingers go stale within the hour.

## CtxDrop (v0.7.0 batch, in flight)

- The batch builds a `.paf.exe` locally. It stays **Unverified**
  until Windows CI compiles and runs it. A locally produced
  `.paf.exe` is an artifact, not a proof.

## The preflight this produced

Every release now passes these checks before it is called
verified. They are the traps above, turned into a gate:

1. The release carries a `.paf.exe` and **no** portable `.zip`.
2. PAL cleanup code is present in the package tree: registry and
   filesystem redirection is cleaned up on exit, and `Data` is
   preserved.
3. Installer icon and launcher icon match the program icon — and
   the finished `.paf.exe` itself carries the program icon.
4. The custom left-side banner is present in the builder's
   branding slot before the build, and proven compiled-in by hash
   afterwards. Never check for the banner's source file inside
   the finished package; the wizard strips it by design.

Verification status, stated plainly: a built `.paf.exe`, the
banner as rendered, and PAL residue on a real Windows machine are
Unverified unless Windows CI compiled the package or the compiled
installer's contents were hash-checked, as in MuseDesktop above.
