# CtxDrop — Real-Project Lessons

Field notes from `SeanShaffer88/CtxDrop`, December 2026. CtxDrop is a
Windows drop-target tool: a small always-on-top tile accepts dropped
files and runs one of 147 catalog actions on them (media, image,
documents, text, archives). It is C# WinForms on `net10.0-windows`,
one executable, with a CLI and an MCP server surface. Releases ship
three assets: an installer, a real PortableApps.com `.paf.exe`, and
an `.mcpb` bundle.

The lessons below are the traps that cost the most time and the
checks that made the work repeatable. Most of them generalize to any
WinForms program that ships its own dark theme.

## 1. Coloring the form does not color the window

Setting `BackColor` and `ForeColor` on a Form colors the form only.
Stock controls keep system colors. In a dark theme the result is
white list boxes, white text boxes, and white combo boxes on a dark
window. GroupBox captions are worse: the caption renders in a fixed
light-theme color whatever the palette says, so section titles go
near-invisible on a dark surface.

The DWM chrome call (`DwmSetWindowAttribute` dark title bar) is not
control coloring. It changes the frame only.

The fix that held: one painter walks the whole control tree and
assigns colors by role.

- Containers and GroupBoxes take the background and the text color.
- ListBox, ComboBox, TextBox, and NumericUpDown take the surface
  color and the text color.
- Buttons take a flat surface fill. A button tagged as the primary
  action takes the accent fill and the on-accent text color.
- A control that must keep its own colors carries a skip tag.

Lists also need owner drawing. A stock ListBox draws its selection
in the system highlight color. Owner-drawn rows take the accent for
the picked row and a luminance-based on-accent text color.

One painter, applied by every form, beat per-form coloring. A fix in
the painter fixes every window at once.

## 2. Stock input borders ignore the palette

ListBox, TextBox, and NumericUpDown draw their border in a fixed
light color. The palette cannot change it. On a dark surface the
border reads as a stark white outline, which also breaks a
"spacing over outlines" design rule.

The fix sits in the same tree painter: themed lists, text boxes,
and spinners get `BorderStyle.None`. The surface color contrast
carries the edge. ComboBox is the exception — it draws its border
from the surface colors and already reads right, so it keeps its
border.

## 3. A Fill control in an AutoSize row can measure to zero

The first Settings layout put each section in a GroupBox with
`Dock = Fill` inside an AutoSize table row, and the section content
also used `Dock = Fill`. Neither side has an intrinsic height. The
measure pass is circular, and it resolves to the caption height.
Two sections rendered empty. The root table then handed all
leftover height in the fixed-height window to the last section.

Rules that came out of it:

- Never pair a Fill-docked container with Fill-docked content in an
  AutoSize row. One side must own a real height.
- A settings-style window reads better with no GroupBoxes at all:
  a bold title label and spacing mark each section.
- Let the form size itself (`AutoSize` with `GrowAndShrink`). A
  window that is only as tall as its content cannot strand empty
  space in one section.

## 4. Two Fill siblings overlap, and z-order is not a switch

The chain editor and its empty state were both `Dock = Fill`
siblings. Shown together, they occupy the same rectangle and one
paints over the other. The design relied on a constructor-time
`BringToFront()` to put the empty state on top. In the shipped
window — standalone and hosted inside another form — the blank
editor won and the "Create a chain" offer never appeared.

The fix removes the fight: exactly one of the two is visible at any
time. The state method sets `empty.Visible = noPick` and
`editor.Visible = !noPick`. No overlap, no z-order, in both the
standalone dialog and the embedded page.

## 5. A window cannot paint until its constructor returns

The Settings window took seconds to appear. The constructor called
the FFmpeg refresh synchronously. That refresh loaded the settings
file a second time and then ran the locator: nine `File.Exists`
candidates ending in a PATH resolver that walks every folder on
PATH with more `File.Exists` calls. One slow or network-backed
PATH entry holds the whole open. The cost is unbounded and depends
on the machine, which is why it passed on the build machine and
failed in the field.

Rules:

- A constructor does no probes, no process runs, and no walks.
  Build the controls, paint, and stop.
- Work that reports a status ("FFmpeg found") runs after first
  paint — from the `Shown` event through `BeginInvoke` — with a
  neutral "checking" text in the control until the result lands.
- Cache the probe result for the session. Later opens fill the
  control at once and never probe again. A user action that can
  change the answer (set up, locate) re-probes on purpose.
- Validating a tool by running it (for example `ffmpeg -version`
  with a multi-second wait) never sits on an open path. It belongs
  behind the user action that picked the file.

## 6. The localization tests derive keys from the code

The test suite builds the English key set by scanning literal
`Loc.T` call sites, the action registry, and a loop over the theme
names for `theme.<id>` keys. Two traps follow.

First, a key the scan cannot see fails in the other direction: the
tile theme list shows a "Graphite" entry that is deliberately not
a popup theme, so no `theme.graphite` key is derived. Adding that
key to the nine locale files failed CI as an unknown key in every
file. The fix was a literal call site with a fallback string —
`Loc.T("theme.graphite", "Graphite")` — at the one place the name
is shown.

Second, plural forms follow CLDR categories per language. A key
that takes `.other` in English may have no `.other` form in
Russian. Copying the English key shape into every locale breaks.

Standing rules for new strings:

- Add the key to all ten locale files with real translations.
  Locale files are alphabetical JSON.
- Keep placeholders identical across languages.
- Audit `&` mnemonics per surface per language.
  `KeyboardAccessTests` pin mnemonic uniqueness in all ten
  languages. A clash can exist in one language only — the English
  Chains surface still carries `&New` next to `Ca&ncel`, found by
  reading, outside the audited groups.

## 7. A watcher must never see its own output

The first watch-folder build wrote outputs into the watched folder.
The watcher saw its own output files and queued them again. The
loop is silent and looks like enthusiasm.

The fix has two halves. Watch runs write to a fixed subfolder
("CtxDrop output") under the watched folder, and the watcher —
which watches the top level only — skips any path inside that
subfolder at enqueue time. Both halves are needed: the subfolder
keeps outputs out of the top level, and the enqueue check holds
even if a file lands there by hand.

Watch rules also gained a preview. A rule matches by a comma list:
an entry that starts with a dot matches the extension, any other
entry is a file-name glob, all case-insensitive, and an empty list
matches everything. The rule dialog lists the files the rule would
take before the rule is turned on. A rule that cannot show its
files is a rule nobody should enable.

## 8. Resume must save the expanded drop, not the raw drop

A run can be stopped and resumed. The first resume build saved the
raw dropped paths. A dropped folder expands to many target files
at run start; resuming from the raw drop re-expanded it against a
changed folder and ran on the wrong set. The pending record now
saves the expanded target paths — the exact files the run started
with. Resume is then a replay of a fixed list, not a new decision.

## 9. "Changes the original" is a flag, not a guess

The action picker shows a review step before an action that can
change the original files. The set is data, not convention: an
action carries `MayTouchInputs`, and chains resolve through their
steps to the same flag. One fact worth recording: the registry has
no delete or shred action at all. The review set is rename-class
actions plus custom actions, and nothing else. A reviewer who goes
looking for a hidden destructive action will not find one.

Sample-first runs follow the same pattern. Three actions
(image resize, image fit, video trim) are marked sample-capable.
With two or more targets, the first file runs alone; the user sees
the picture, or the before/after facts for video; "Run the rest"
appends to the same run record, so one undo covers the whole run.
One limit: GDI+ cannot decode WebP, so a WebP fit sample shows
facts instead of a picture.

## 10. GitHub mechanics that cost time once

- The connector's `push_files` takes plain-text content. Passing
  base64 writes the base64 into the repo as the file content.
- The CLI form works: `github push-files` with a NUL-delimited
  paths file built from `git diff --name-only -z`. The call-tool
  form with `source_dir`/`paths_file` arguments fails — it wants
  a file array.
- A pull request with merge conflicts shows zero check runs. Check
  mergeability before reading missing CI as a stall.
- CI status reads fastest from the public check-runs API for the
  commit. The connector has no workflow-log tool; when a job
  fails, read the job log through a browser task on the job page.
- The connector cannot write `.github/workflows/*`. Those files
  land through the GitHub upload page, one folder per batch,
  never through the web text editor. The editor once sat on an
  edit page for 50 minutes without saving.
- `merge_pull_request` takes the argument name `pullNumber`.

## 11. The release pipeline, as proven

- One code version source: `Directory.Build.props` carries
  `<Version>`. The changelog and README carry the version as text.
  The preflight greps for the old version string outside history
  text before anything is tagged.
- The Release workflow has two triggers: push a `v*.*.*` tag, or
  `workflow_dispatch` with a version. Re-read
  `.github/workflows/release.yml` before each release. For tag
  pushes, require green main release-prep CI/tests, then create one
  lightweight `vX.Y.Z` tag on that commit; the push starts
  packaging and publishing. For manual dispatch, pass the version
  without `v` and let the workflow create the tag and release.
  Do not mix paths. Keep the matching dated changelog section ready.
- Verified on `v0.21.0`: prep CI/culture tests passed on
  `c7650ae`; the tag-triggered Release run passed and published
  the installer, `.paf.exe`, and `.mcpb`. Verify the tag SHA,
  successful run, release page, and all assets. Listing assets is
  not binary integrity verification; download and match GitHub asset
  digests before claiming that.
- CtxDrop's release shape is Setup.exe + `.paf.exe` + `.mcpb`.
  There is no SHA256SUMS.txt for this project; the GitHub asset
  digests are the sums of record.
- Dispatch through a browser session that is already signed in.
  A fresh browser lands signed out and stalls on a one-time code
  while the run waits.
- Verification, every release: download all assets again, hash
  them, and match the GitHub digests. Extract the `.paf.exe`
  inertly (7-Zip) and hash the compiled-in
  `$PLUGINSDIR\modern-wizard.bmp` against the source banner. The
  PortableApps installer compiles branding in and deletes the
  tree-side bitmaps, so a tree-side banner check proves nothing.
- The release report includes the release page link. Its absence
  was called out once; it is part of the report now.

## 12. Build and test environment traps

- `global.json` pins SDK 10.0.400. The Linux build VM carries
  10.0.100. Swap the pin, build with
  `-p:EnableWindowsTargeting=true`, then restore `global.json`
  byte-identical before committing.
- The WinForms test suites cannot run on the Linux VM: there is no
  WindowsDesktop runtime, and vstest cannot reach its testhost
  there at all. Windows CI is the full gate. The local gate is a
  clean Release build, and on-screen behavior stays Unverified
  until the program runs on a real Windows desktop.
- Subagents that build a slice cannot push: connector writes are
  denied in that context. The parent pushes, opens the PR, watches
  CI, and merges. Do not ask a builder for mid-flight status — a
  status message can end its run.

## 13. Known limits recorded during development

- Media full-decode verification caps at 256 MB. JSON verification
  caps at 64 MB.
- The audio tag action cannot embed cover art.
- The print action uses the default printer only.
- ASS subtitle timing shift is not supported.
- `.cbr`, `.img`, and `.udf` inputs are not accepted.
- COVERAGE.md counts were corrected by hand for one release. The
  regeneration step must run on Windows and is still owed.

## Packaged dry runs must start without saved state

The CtxDrop 1.6.0 preview introduced the shared CLI/MCP plan, which
validates an action without invoking it. The initial first-launch test
through the bundled executable exposed an incidental config file write in
application startup, even though the in-process plan tests passed. The
fix uses a non-creating settings load for CLI planning and the MCP server.

Start the exact packaged executable in a fresh portable workspace with
synthetic files. Compare the input, existing output, configured directory,
and app state before and after both plan entry points. Name any expected
diagnostics explicitly: CtxDrop's existing MCP start/stop log is not a
conversion output. Then run one real conversion with a name collision and
check the output bytes and original hashes separately.

The runnable [aitools MCP plan proof](https://github.com/SeanShaffer88/aitools/blob/6055610024dcb9c47c0d86ff2f3555b321c2cf15/docs/CTXDROP-MCP-PLAN-PROOF.md)
verified this workflow on Windows 11 x64 with a hash-pinned CtxDrop preview
bundle. It covers one TXT-to-HTML action; it cannot certify arbitrary
converters, write permissions on other folders, or Windows installer
lifecycle. There is no duplicate harness in DevTools.
