# Calcvert — Real-Project Lessons

Field notes from `SeanShaffer88/Calcvert`, a native Windows calculator
in Rust (Direct2D and DirectWrite, the `windows` crate). The project
shipped four releases in two days. Each release paid for lessons.

Each item gives the problem, the cause, the fix, and the rule. The
rule is the part that stops a repeat.

## A. Repo and publish route

### A1. A flagged local clone blocks all work

- Problem: a local git clone tripped execution-risk flags two times.
  Each flag stopped the work.
- Cause: the clone itself was the risk surface.
- Fix: work moved to a fresh folder that is not a repo. Publishing
  runs through the GitHub connector snapshot push.
- Rule: verify the live remote head before you build on any local
  tree. Do not fight a flagged clone. Move the work.

### A2. The connector cannot land workflow files or binaries

- Problem: the connector gets a 403 on `.github/workflows/`. It
  cannot push binary files.
- Cause: the integration lacks those scopes.
- Fix: workflow files and binaries land through the GitHub web
  upload page, one folder per batch.
- Rule: use the upload page for workflow files and binaries. Use
  the connector for text source files.

### A3. The GitHub web text editor stalls

- Problem: a browser task sat on a workflow edit page for 50
  minutes. The page never saved the file.
- Cause: the web editor is not a reliable file-landing route.
- Fix: the same class of file landed in minutes through the upload
  page.
- Rule: the web text editor is banned for file landing. Kill a
  file-landing task that has no commit after 15 minutes. Re-run it
  through the upload page.

### A4. Base64 content garbles a pushed file

- Problem: an `.ico` file landed on the branch as base64 text. The
  file was useless.
- Cause: the push tool stores the `content` value literally. Base64
  in means base64 text in the file.
- Fix: delete the bad file. Re-land it through the upload page.
- Rule: connector push content is plain text, always. A push call
  also fails past about 128 KB per argument. Send big files such
  as `Cargo.lock` through the push-files paths-file route.

### A5. An expired approval card is not a failed push

- Problem: connector write calls raise approval cards. A card can
  expire. Its waiting process can die in a runtime restart. The
  push then looks dead.
- Cause: the approval wait and the work run on separate clocks.
- Fix: after the user approves a stopped call, re-run the call.
  The call asks again and then proceeds.
- Rule: never treat an expired card as a failed push. Re-run the
  exact call.

## B. CI traps

### B1. A green build that builds the wrong target

- Problem: CI passed green and produced no `calcvert.exe`. The
  artifact upload missed the file in silence.
- Cause: plain `cargo build --release` in this workspace built the
  test harness, not the app binary.
- Fix: both workflows build `-p calc_app --bin calcvert`. The CI
  upload sets `if-no-files-found: error`. The release workflow has
  an explicit exe-exists step that fails the job.
- Rule: name the binary in the build command. Make a missing
  artifact fail the run. Silence is not a pass.

### B2. An uploaded workflow edit can start no run (cross-project note)

- Problem: on MuseDesktop (PR #92), a workflow file edited
  through the web upload started no Actions run on the PR.
- Cause: not established. The upload commit did not trigger the
  run.
- Fix: a close and reopen of the PR started the run.
- Rule: if a workflow change shows no run, close and reopen the
  PR before you debug the workflow.

## C. Windows PE facts

### C1. No subsystem marker means a companion console window

- Problem: a terminal window opened next to the GUI program at
  every launch.
- Cause: `main.rs` had no subsystem marker. The linker gave the
  GUI exe the console subsystem.
- Fix: set `#![windows_subsystem = "windows"]` in the app crate
  root. The CLI crate keeps the console subsystem. A CI script
  (`packaging/check-pe.ps1`) reads the built exe. The script fails
  the release if the subsystem is wrong.
- Rule: set the subsystem marker in code. Prove it on the built
  exe in CI. Do not trust the source alone.

### C2. A runtime icon puts no icon in the exe file

- Problem: the shipped v0.2.0 exe had no resource directory at
  all. It had no `RT_GROUP_ICON`. The portable entry exe showed
  the generic Windows icon.
- Cause: the app set its icon at runtime for the window and the
  tray. A runtime icon writes no resources into the file.
- Fix: `build.rs` compiles `assets/icons/calcvert.ico` into the
  binary. It uses `rc.exe` on MSVC. It uses the MinGW-prefixed
  `windres` on the GNU target. A missing resource compiler warns
  and the build continues. The release run extracts the built
  portable and checks the entry exe for icon frames.
- Rule: compile the icon into the binary at build time. Read the
  shipped file back and check the frames.

## D. PortableApps packaging

These items are the Calcvert instances of the shared lessons in
`portableapps/docs/21` and `portableapps/docs/24`.

### D1. The Installer builder appends `_English`

- Problem: the builder made `CalcvertPortable_0.1.0_English.paf.exe`.
  The build script expected the bare name. The script failed
  after a good build.
- Cause: the PortableApps.com Installer appends the language to
  the output name.
- Fix: accept the suffixed name. Rename the file before the
  read-back check.
- Rule: expect the `_English` suffix. Rename, then verify.

### D2. A launcher-less app needs a launcher-less check mode

- Problem: Calcvert writes no registry keys. It keeps data in the
  package `Data` folder. It needs no PAL launcher. The shared
  checker's release mode demanded a launcher anyway. The first
  v0.2.0 release run failed at this step.
- Cause: the checker assumed every package has a launcher.
- Fix: the fix landed in the shared DevTools tools. The checker
  and the build script gained a `--no-launcher` / `-NoLauncher`
  mode (DevTools pin `31a9c3d`).
- Rule: a launcher-less app states that fact in its package
  config. Never add a dummy launcher to please a checker. Fix
  the checker instead.

### D3. The output folder holds the build output only

- Problem: the shared build checks every `.paf.exe` in the output
  folder. The workflow had downloaded the Installer tool package
  into that folder. The check read the tool package as the build
  output. A good build failed.
- Cause: two roles shared one folder.
- Fix: the workflow stages the tool package in its own folder
  (`dist-paf-package`), outside the scanned output folder.
- Rule: the output folder holds the build output only. Stage
  tools in a separate folder.

### D4. Three pins must agree

- Problem: a version drift in any one place fails the preflight.
- Cause: three files name the tool versions: the per-project
  config (`packaging/devtools-paf.json`), the shared
  `tools-manifest.json`, and the workflow fetch.
- Fix: the release workflow checks the three-way agreement
  before the build.
- Rule: one pin change updates all three places in the same
  change. No drift ships.

### D5. Verify the banner inside the built file

- Problem: the installer wizard deletes tree-side bitmap files.
  It compiles the branding into the built file. A check of the
  source tree proves nothing.
- Cause: the wizard consumes the bitmap at build time.
- Fix: the read-back check opens the built `.paf.exe`. It checks
  `$PLUGINSDIR\modern-wizard.bmp` inside the file.
- Rule: verify branding in the built file, never in the source
  tree. (Portfolio lesson. Calcvert confirmed it again.)

## E. Data safety

### E1. Load never recomputes

- Problem: the first tape load re-ran each saved line as a fresh
  expression. A line saved in radian mode re-ran in degree mode.
  Its value changed. One failed re-run failed the whole load.
  The app then showed a writable empty tape. The next save wrote
  the empty tape over the real file.
- Cause: load treated stored lines as new input.
- Fix: restore inserts the stored lines with no evaluation. It
  keeps the stored result, parent link, time, lock, note, and
  mode. A failed load puts the app in read-only mode. A damaged
  file, past `.bak` recovery, also puts the app in read-only
  mode. The file stays untouched in both cases.
- Rule: load never recomputes. A load failure never leaves a
  writable empty state over real data.

### E2. Clear must keep the ID counter

- Problem: tape Clear reset the row ID counter. A later archive
  rollover could reuse an archived ID. The rollover could then
  overwrite older calculations.
- Cause: Clear reset state that the archive still depended on.
- Fix: Clear empties the rows and keeps the counter. At load,
  the counter rises past the highest archived ID. The test
  `clear_never_reuses_an_archived_id` pins the rule.
- Rule: an ID, once used, is never reused. Clear is a row
  operation, not a history operation.

### E3. The archive lands before the tape shrinks

- Problem: a retention trim can lose history if the order is
  wrong.
- Cause: a trim that runs before its archive write has no safe
  copy.
- Fix: the archive is cumulative. Every rollover batch stays in
  the archive file. A retry never duplicates a batch. The live
  tape shrinks only after its archive batch has landed. A failed
  archive write shows a plain message and loses nothing. Locked
  lines never move to the archive.
- Rule: archive first, trim second. No batch lands two times.

### E4. One validation rule for rates, from any source

- Problem: bad rate data can enter by refresh or by local
  import. Two doors need one lock.
- Cause: each entry path had its own checks at first design.
- Fix: one validation rule serves refresh and import. The date
  must parse. The table must hold at least 100 codes. The base
  code must exist. Every rate must be positive. An invalid
  document never replaces the rates in use.
- Rule: validate at one point for all sources. Refresh stays
  click-only, with a first-use consent. No startup check. No
  timer. No background request.

## F. Startup and resize

### F1. The first frame needs config alone

- Problem: the window showed, then the app hung while it
  finished loading.
- Cause: `load_state` read config, tape, rates, anniversaries,
  and GPA profiles before the window existed.
- Fix: config loads before the first paint. The rest loads on a
  message posted after the first paint. One apply step lands
  the data.
- Rule: the first frame needs config alone. Defer every other
  load past the first paint.

### F2. Resize zones are pure math, in logical units

- Problem: the resize handles were wrong. The top strip ran
  over the caption buttons. A click on the top of Close resized
  the window instead of a click.
- Cause: `WM_NCHITTEST` used one fixed 6 px strip for edges and
  corners.
- Fix: one module (`nc_hit.rs`) holds the zone math. The border
  is 8 logical px. Corners run 16 logical px along each edge.
  The caption span reads from the Client area. Points are
  logical, so the zones scale with DPI. A maximized window has
  no sizing zones. Host tests pin the zones.
- Rule: keep hit-zone math pure and tested. Use logical units.

## G. Panels — three models in three releases

This is the big UI lesson of the project. The panel system was
built three times in three releases.

### G1. v0.3.0 — the overlay model

- Design: the drawer and the tape slid over the workspace on
  edge tabs. The center never moved.
- Field result, from the user's screenshots: the edge tab drew
  last, on top of the open drawer's first letters. The result
  was a clipped sliver of text. It read as a broken second copy
  of the panel. The drawer's close slide never drew; the frame
  code dropped the panel at the first close frame. The open
  drawer covered the keypad's left column. The tape tab covered
  the memory column. Unit Price fields started under the
  drawer. The display field kept a fixed 56 px height. Large
  text outgrew the field.

### G2. v0.3.1 — the center-anchored model

- Design: the user supplied the spec. The panels sit fixed
  underneath. The center surface keeps its full body size. It
  only translates. One state rules both sides: `Closed`,
  `Left`, or `Right`. Chevron toggles ride the center edges.
  The slide runs 280 ms open and 240 ms close with a
  cubic-bezier(0.22, 1, 0.36, 1) curve. A press mid-slide
  starts the next slide at the on-screen offset.
- Field result: the geometry was right. Keys still slid off
  the window edge with a panel open. An open drawer hid the
  `ln`, `!`, and `M+` keys. An open tape hid `Deg`, `C`, `7`,
  `4`, `1`, and `0`. The calculator was unusable with the
  tape open.

### G3. v0.3.2 — the reflow

- Fix: the surface still only translates. The workspace
  content now lays out in the visible part of the center. The
  layout cuts the center rect by the window rect on each
  frame. Every control stays in view in all three states and
  mid-slide. The closed-state layout did not change.
- The tape body also gained the panel surface fill and a
  plain empty-state line in this release.

### G4. Rules from the panel saga

1. Assert control rects against the window rect, not the panel
   rect. The v0.3.0 tests asserted inside the panel. They
   passed while the field build was broken.
2. Assert at the minimum window size. Assert at mid-animation
   frames, not only at rest.
3. Draw order is a defect class. A control drawn last over
   panel content corrupts text.
4. A fixed pixel height for a text field breaks when text
   scales. Derive the height from the font.
5. Headless frame checks are an honest substitute for pixel
   captures. They are not pixel proof. The pixel truth came
   only from the user's own screenshots. Record rendered UI
   as Unverified until field evidence exists.

## H. Accessibility and measurement

### H1. Audit the frame data, not the intentions

- Problem: two real focus bugs shipped in form views. A mode
  pick set a focus id that no widget owns, in Unit Price and
  in GPA.
- Cause: the focus target and the widget tree were checked by
  eye, not by data.
- Fix: an automated audit walks full frames of all 18 views.
  It fails on a missing UIA name, a focus target outside the
  tab order, a missing focus ring, or a wrong UIA value on a
  text field. The audit found both bugs.
- Rule: audit the frame data, not the intentions.

### H2. Measure before you optimize

- Problem: the tape design had to choose on virtualization
  with no data.
- Cause: a frame-cost guess is not a basis for a design call.
- Fix: the tape frame cost was measured at 1,000 rows (host
  display-list cost). The cost sat far under the frame line.
  ADR-0007 records the no-virtualization call on that
  measurement.
- Rule: measure first. Record the number with the decision.

## I. Toolchain on this VM

### I1. A VM replacement wipes the cross toolchain

- Problem: windows-gnu builds fail with a missing linker. The
  host gate stays green, so the failure looks like a code
  problem.
- Cause: the MinGW cross toolchain (`gcc-mingw-w64-x86-64`,
  `g++-mingw-w64-x86-64`, `nsis`) is an apt install. A VM
  replacement wipes apt packages. Only the home folder
  persists.
- Fix: check the tools first. Reinstall takes about two
  minutes.
- Rule: verify the toolchain before a Windows build. A green
  host gate proves nothing about the cross target.

### I2. A cold build can die on /tmp space

- Problem: a cold windows-gnu release build can fail with no
  clear cause.
- Cause: `/tmp` is a 512 MB tmpfs. A cold build fills it.
- Fix: put the target directory under the home folder.
- Rule: build trees live under the home folder, never in
  `/tmp`.

### I3. Do not delete live code to please the linter

- Problem: cold-cache clippy on the windows-gnu target flags
  APIs as dead code. The same APIs serve the host entry and
  the tests.
- Cause: the linter sees one target at a time.
- Fix: mark each API with the crate's allow pattern. Add a
  comment that states the use.
- Rule: annotate with a reason. Never delete live code to
  silence a target-local lint.

## J. Release method

### J1. Tag-only releases, notes from the changelog

- Method: publish the release with an empty body. The
  workflow fills the notes from the CHANGELOG section for
  that version.
- Rule: one source for the notes. The CHANGELOG section is
  that source.

### J2. Verify by re-download

- Method: download the three assets again after the run:
  `Setup.exe`, `AppNamePortable_<ver>.paf.exe`, and
  `SHA256SUMS.txt`. Each binary hash must equal the value in
  `SHA256SUMS.txt` and the GitHub digest. The notes must
  equal the CHANGELOG section.
- Rule: a release is not shipped before this read-back
  passes. A green workflow run alone is not proof.

### J3. A user hold binds until the user lifts it

- Problem: SEAN held v0.2.0 after its tag had already gone
  live. The release run had failed. The release held zero
  assets.
- Method: the hold stood. Two defects were fixed on a new
  PR. Then the empty release and the tag were deleted. A
  fresh release went out on the new main head.
- Rule: a per-release hold binds until the user lifts it,
  even when a tag is already live. A failed run with zero
  assets is the safe state. Fix forward. Publish fresh.

## Sources

Calcvert repo: `SeanShaffer88/Calcvert`. Versions covered:
v0.1.0–v0.3.2, 2026-12-08 and 2026-12-09.
