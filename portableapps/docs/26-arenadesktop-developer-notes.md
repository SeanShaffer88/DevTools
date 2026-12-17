# 26 — ArenaDesktop Developer Notes: Problems, Solutions, Traps, and Fixes

Field notes from `SeanShaffer88/ArenaDesktop`, October–December 2026.
ArenaDesktop is a C# / .NET Windows desktop app with a WebView2 shell.
It ships as Setup.exe plus a real PortableApps.com `.paf.exe`.
Every lesson below cost a failed build, a failed release, or lost hours.
Each lesson states the problem, the cause, and the fix.

Read the PAF sections with [`21`](21-lessons-from-real-projects.md),
[`22`](22-appwrap-portable-launcher-lessons.md), and
[`24`](24-paf-failure-root-cause-and-shared-tooling.md).
Those files hold the cross-project record and the shared tooling.
This file holds the full ArenaDesktop record.

## Packaging and PAF

### 1. The build script expected a committed launcher

Problem: the first PAF release run failed after the merge.
The build script looked for `packaging/paf/ArenaDesktopPortable.exe` in the tree.
Cause: the PortableApps launcher is a build output, not a source file.
No clean checkout holds it.
Fix: generate the launcher in CI with the pinned Launcher Generator 2.2.9.
Never commit the launcher.

### 2. The wizard deletes tree-side branding

Problem: a banner placed in the package tree did not reach the built package.
Cause: the PortableApps.com Installer wizard deletes bitmaps in the tree.
It compiles branding in from its own branding slot.
Fix: wire the banner and the icon into the extracted builder package's branding slot.
Verify the built `.paf.exe`, not the tree.
Extract `$PLUGINSDIR\modern-wizard.bmp` from the built file.
Compare it byte for byte with the source banner.
Never look for the banner under `Other\Source`.

### 3. The installer timed out at 600 seconds

Problem: the PortableApps.com Installer timed out in the release run.
Cause: the hand-built tree lacked root `help.html`.
It also lacked `App\AppInfo\appicon_16.png` and `App\AppInfo\appicon_32.png`.
A missing piece makes the installer wait on an interactive prompt.
A prompt in CI never gets an answer, so the run only times out.
Fix: stage `help.html` and the 16, 32, and 256 px icon PNGs.
Check the unattended contract before the wizard runs.
Raise the cap to 900 seconds.

### 4. The icon-frame check read the 256 px frame as 0x0

Problem: the preflight said the 256 px PNG frame in `arena.ico` was 0x0.
The icon was good. It held nine frames and one true 256x256 frame.
Cause: PowerShell shifts a `[byte]` in 8-bit width.
`[byte]1 -shl 8` gives 0, so `Get-PngSize` read the size as zero.
Fix: cast to `[int]` before the shift in `Get-PngSize`.

### 5. The contract check failed on AppID casing

Problem: the package contract check failed on a correct package.
Cause: `appinfo.ini` held `AppId=` with a small d.
The check needs the exact key `AppID=ArenaDesktopPortable`.
Fix: write `AppID` with exact casing.
Case and spelling matter in every PortableApps INI file.

### 6. The Format Type value must be exact

Problem: the package format check rejected the tree.
Cause: `[Format] Type` in `appinfo.ini` held a wrong value.
Fix: `[Format] Type` must read `PortableApps.comFormat`.

### 7. The installer discards /S outside the Platform

Problem: the PortableApps.com Installer opens its wizard when run directly.
It ignores the `/S` silent switch in that route.
Cause: the installer template honors silent mode only under the PortableApps Platform.
No packager-side fix exists.
Fix: take the payload by inert extraction instead of a direct install.
Create the `Data` folder by hand after extraction.
An installer archive never holds an empty folder.

### 8. Hand-rolled build scripts diverge

Problem: every project held its own `build-paf.ps1`.
Each fix lived in one repo only. The next project hit the same trap again.
Cause: no shared packaging tool existed.
Fix: ArenaDesktop uses the shared DevTools tools at pin `34ad1cc`.
A thin wrapper calls the shared `build-paf.ps1` and `check-package.py`.
Sizes and hashes of the tools and the installers sit in `packaging/portableapps.json`.
A dispatch-only `paf-rehearsal.yml` proves the whole packaging path before any tag.
Read docs/24 for the full root-cause study.

## Portable mode

### 9. Data beside the exe dies on upgrade

Problem: portable data sat in `data\` beside the executable.
A PortableApps upgrade wipes `App\`. The first upgrade would delete user data.
Cause: `portable.txt` beside the exe selects `data\` beside it.
The PortableApps layout keeps `Data\` at the package root, outside `App\`.
Fix: the app detects the PortableApps Data root itself in `SettingsLocation`.
Settings and WebView2 profiles live under that root, so sign-in travels.

### 10. An environment-variable shortcut breaks portable detection

Problem: an early design routed the data root through `ARENADESKTOP_HOME`.
Cause: that variable resolved as "not portable" in the app's own detection.
The shortcut and the layout detection fought each other.
Fix: detect the layout from the package structure, not from a variable.
Do not add an env-var bypass around portable detection.

### 11. The updater asset name is a contract

Problem: the portable work put the updater contract at risk.
Cause: the updater downloads only `ArenaDesktop-Setup-v<version>-x64.exe` plus `SHA256SUMS.txt`.
That asset name is pinned by shipped builds.
Fix: never rename the Setup asset.
Portable mode gates the updater off.
Portable mode offers only `ArenaDesktopPortable_<version>.paf.exe`.
It never offers the Setup installer.

## GitHub workflow and the release route

### 12. The connector cannot write workflow files

Problem: pushes to `.github/workflows/` fail with 403.
Cause: the GitHub App lacks the workflows permission.
Fix: land workflow files through the browser upload page only.
Never use the GitHub web text editor for file landing.
The editor stalled for 50 minutes on another project and never saved.
Upload one folder per batch.

### 13. A workflow must exist on the default branch before dispatch

Problem: a new `workflow_dispatch` workflow on a branch could not be run.
Cause: GitHub registers a dispatch workflow only when the file sits on the default branch.
Fix: land the workflow file on main first.
Then dispatch it on any branch.
This cost one cycle with `screenshot-capture.yml`.

### 14. Connector pushes need plain text and a size check

Problem: base64 content landed in a repo file as literal base64 text.
Cause: the connector writes the `content` value as-is.
A second trap: the CLI file path hits a limit near 128 KB per argument.
Fix: send plain text only.
Verify every remote blob SHA against the local `git hash-object` after a push.
A hash match is the proof. A success message alone is not.

### 15. A draft release does not mint the tag

Problem: saving a draft release created no tag.
Cause: the current GitHub UI mints a tag only on publish.
Fix: publish an empty placeholder release at the target commit.
Delete the release object at once. Leave the tag in place.
Then the tag-triggered workflow builds the real release.
ArenaDesktop `release.yml` fails if a release object exists for the tag.
Delete the placeholder before the workflow reaches the publish step.

### 16. Prove the release shape after publish

Problem: a release can look right on the page and still be wrong.
Fix: the shape is Setup.exe plus `ArenaDesktopPortable_<ver>.paf.exe` plus `SHA256SUMS.txt`.
Re-download both binaries after publish.
Match both SHA-256 values against `SHA256SUMS.txt`.
Extract the banner from the shipped `.paf.exe` and compare it byte for byte.
Confirm no portable ZIP exists.
Only then call the release verified.

### 17. A quiet worker may wait on an approval card

Problem: two merge workers sat idle for hours overnight.
Each looked stalled. Neither was.
Cause: each worker waited on a connector approval card.
A card times out after about 30 minutes with no tap.
Fix: check pending approvals before you call a worker stalled.
Two timed-out `create_branch` cards held the v0.28.0 merges for about seven hours.
Re-run the blocked call to raise a fresh card when the user is present.

### 18. Parallel branches conflict in shared files

Problem: PR #87 conflicted with main after PR #86 merged.
Both branches added entries at the same spot in `DECISIONS.md`.
`CHANGELOG.md` carries the same risk.
Cause: parallel branches from one base edit the same shared files.
A content push never clears GitHub's dirty mark.
Fix: cut a replacement branch from current main.
Apply the change set. Hand-merge the shared files so both entries survive.
Open a replacement PR. Close the old PR as superseded.
PR #88 replaced PR #87 by this route.

### 19. Live views and status pings can be stale or wrong

Problem: the Actions job view showed a finished job as running.
Scheduled status pings reported conflicts and merges that never happened.
Cause: the live job view can stay stale for a long time.
A pinger reads state once and can misread it.
Fix: reload the page before you call a job stuck.
Verify every claim against the live source before you act on it.

## Tests and gates

### 20. vstest cannot reach its testhost on this VM

Problem: `dotnet test` times out on this VM, even with a long limit.
Cause: vstest cannot connect to its testhost here.
Fix: build Release first.
Copy the xUnit console runner into the test bin folder.
Run the runner from that folder against the test DLL.
Running the runner from its NuGet path fails the source-contract tests.
Those tests find the repo by walking up from the bin folder.

### 21. A FlaUI UIA timeout is a flake shape, not a verdict

Problem: a UI test run failed with a FlaUI UIA timeout.
No assertion failed. Only version and docs files had changed.
Cause: the UI automation layer can time out under load.
Fix: read the job log first.
A timeout with no assertion failure is the known flake shape.
Re-run the failed jobs through the browser.
Never merge on a red check.

### 22. Prove pure moves with member multisets

Problem: big file splits must prove that no code changed.
Fix: compare member name-and-signature multisets before and after.
Member text must match, blank lines aside.
A source-contract test that pins a string moves to the new partial file.
It keeps the same assertions.
The PR body flags each repoint.
This route split `MainWindow.xaml.cs` from 5,799 lines to 2,810 lines.

## App lessons

### 23. A schemaVersion field is not a migration path

Problem: the settings file held a `schemaVersion` field and no path behind it.
A renamed setting had no step. Two moves lived as one-off repairs.
A file from a newer build loaded, and the next save destroyed its newer values.
Unknown fields died in a load and save round trip.
Fix: a gate in Core runs on the raw JSON before any value is read.
One step runs per version. A file with no version counts as schema 1.
The gate keeps a `.bak` copy of the old file before the upgrade.
Unknown fields ride through the gate and the model.
A file from a newer build moves whole to `settings.json.newer-<stamp>`.
The app loads defaults. It never overwrites the newer file.
Settings import uses the same gate.

### 24. Self-measurement needs a normal-mode start

Problem: the app needed real launch numbers, and the smoke test gave none.
Cause: the `--smoke-test` start waits only for WebView2 init.
It can exit before the first navigation.
Fix: the shell writes one `[launch]` line to `run.log` at first navigation.
The line holds time to first page, working set, and open tab count.
A CI baseline uses two normal-mode starts.
The first start warms the profile. The second start is the measure.
CI numbers are runner numbers. They are not retail-machine numbers.
Label them so in `PERFORMANCE.md` and in the README.

### 25. Screenshot capture uses the user's own doors

Problem: the README needed real screenshots of five surfaces.
Fix: a `--capture-screenshots <folder>` mode does the work.
The mode runs before the single-instance mutex.
It opens each surface through the same door a user takes.
It photographs the real window with PrintWindow in full-content mode.
A valueless flag captures nothing.
The captures are CI-runner captures, signed out.
The README says so. The manual signed-in list stays owed.

### 26. Audit script use by class, not by fear

Problem: a no-injection rule needs an audit method, not a grep panic.
Fix: classify every script hit.
Class (a) is the explicit opt-in bridge.
The scoped file bridge registers only while sharing is on.
It refuses any source but exactly `https://arena.ai`.
Class (b) reads and changes no page content.
The `ExecuteScriptAsync("1")` liveness ping and the built-in Find API sit here.
No `AddHostObjectToScript` exists. No `CallDevToolsProtocolMethod` exists.
The rule text stands in the project's `docs/PROJECT_RULES.md`.

### 27. A flagged clone blocks work; a fresh folder routes around it

Problem: a security flag on the local clone barred git work, builds, and tests in it.
Fix: use the fresh-folder route.
Populate a new folder from the main source archive.
Read repo state through the connector. Run the gate in the fresh folder.
Push through the connector.
Never build on a local tree before you check it against live GitHub head.
A stale clone builds the wrong code with full confidence.

## The short list

- Generate the launcher. Never commit it.
- Verify the built package, never the tree.
- Stage the full tree, or the wizard waits forever.
- Cast before you shift in PowerShell.
- Exact casing wins INI checks.
- Data lives at the package root, or the first upgrade deletes it.
- The Setup asset name is a contract. Do not rename it.
- Workflow files land by upload page only.
- A tag comes from a publish, not from a draft.
- Check pending approvals before you call a worker stalled.
- A replacement branch beats a forced push on a dirty PR.
- Runner numbers are not machine numbers. Label them.
