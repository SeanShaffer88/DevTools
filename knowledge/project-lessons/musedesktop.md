# MuseDesktop — project lessons

Project: MuseDesktop (C# / WPF + WebView2, Windows 11 x64).
This file holds the hard lessons from its development.
Each item names a problem, a cause, and a fix or a rule.

## Test gate on the Linux VM

- Problem: `dotnet test` cannot run the Core suite on the Linux build VM.
- Cause: the vstest host cannot reach its testhost on this VM. The run times out.
- Fix: run the suite with the xUnit console runner. Copy the runner files into the test bin folder first. Run the runner from that folder.
- Trap: a run from the runner's NuGet path fails the source-contract tests. Those tests locate the repo by walking up from the binary folder.
- Rule: the repo holds the locator in `tests/MuseDesktop.Core.Tests/RepoPaths.cs`. Use it for every repo-root lookup in tests.

## GitHub connector limits

- Problem: the GitHub connector refuses writes to `.github/workflows/`.
- Cause: the GitHub App lacks the `workflows` permission. The call returns 403.
- Rule: land workflow files through the upload page. Merge a pull request that touches workflow files in the signed-in browser. The connector merge returns 403 for the same cause.
- Problem: a connector snapshot commit cannot clear a merge conflict.
- Cause: a snapshot commit has no merge parent.
- Fix: close the pull request. Re-land the work from current main in a new pull request.
- Problem: a connector push to an open pull request often starts no CI runs.
- Fact: a close and reopen of the pull request started the runs once and failed to start them twice.
- Rule: an upload-page commit on the branch starts runs with high reliability. Use that route when runs must start.

## File landing

- Rule: workflow files and binaries land through the GitHub upload page only. Upload one folder per batch.
- Rule: the granted file carries its exact target name before the upload. The upload page offers no rename step.
- Problem: the GitHub web text editor sat on one workflow file for 50 minutes and never saved.
- Rule: the web text editor is banned for file landing.
- Problem: a hand-copied workflow file broke `release.yml` in one release run.
- Cause: a markdown fence copy corrupted one Python string line in the file.
- Rule: never copy a full workflow file through a markdown fence. Take the last good file. Change only the step the task needs.

## Tags and releases

- Fact: the connector cannot create releases or tags.
- Fix: the placeholder trick mints a tag. Publish a placeholder release on the target commit. Delete the release. Keep the tag.
- Rule: the tag then starts the tag-only release workflow. CI builds and publishes the real release.

## GitHub API limits

- Fact: the public GitHub API allows 60 unauthenticated calls per hour. Heavy polling spends the full budget fast.
- Rule: poll the API at most once per 2 minutes.
- Fact: job logs and job summaries are not part of the API data.
- Rule: read logs and summaries in the signed-in browser.
- Rule: browser work uses the cloud browser and its signed-in session only. The device browser sign-in asks for mobile push digits. Those digits time out before the work moves.

## PortableApps traps

- Problem: a check for the installer banner in the package tree can never pass.
- Cause: the PortableApps.com Installer compiles branding in from its own `App\installer` slot. The wizard deletes bitmap files from the package tree.
- Rule: verify the banner inside the built `.paf.exe`. Read `$PLUGINSDIR\modern-wizard.bmp` with 7-Zip. Its hash must match the source banner hash.
- Problem: the PortableApps.com Installer does not install silently outside the PortableApps Platform. A direct run opens the wizard and waits.
- Fix: take the payload by inert 7-Zip extraction. Create the `Data` folder by hand. An installer archive holds no empty folder.
- Rule: build every `.paf.exe` with the shared tools in this repo at a pinned commit. Per-project hand-written build scripts drift apart. Each fix then lives in one repo only.

## Pin sweeps

- Problem: a CrimsonInstall pin bump passed three files and still broke a proof run.
- Cause: the pin stood in four kinds of places. It stood in `packaging/crimsoninstall.json`. It stood in `ci.yml` and `release.yml`. It also stood inside two proof workflows. Each proof workflow held its own stub download step with the old value.
- Effect: the proof build step refused the old stub and stopped. No proof leg ran.
- Rule: a pin bump sweeps the whole repo for the old value. Workflows count as pin sites.

## CrimsonInstall contract

- Fact: a silent install takes `--install --silent`.
- Trap: `/S` is an unknown argument. An unknown argument is a hard error with exit code 1.
- Trap: a bare `--silent` opens the installer window and installs nothing.
- Fact: `--launch` reopens the app after the install.
- Rule: `close_running = true` stands at the top level of `installer.toml`. A key under a section belongs to that section. The packer rejects an unknown section key.

## The downgrade defect

- Problem: every real rollback failed at the install step with exit code 1.
- Cause: CrimsonInstall v0.13.0 refused every downgrade without `--force`. The app rollback path starts the kept installer with no arguments. No prompt path existed.
- Find: an end-to-end CI proof of the rollback path found the defect. Unit tests on each side did not.
- Fix: CrimsonInstall v0.14.0 adds a prompt in the installer window. One pure check feeds both the silent guard and the window prompt. The window asks before any file write. The confirm button installs with force.
- Rule: the silent path still refuses a downgrade without `--force`. No prompt exists in a headless path.
- Lesson: a proof that drives the real path end to end finds defects that side-by-side unit tests cannot.

## Smoke test design

- Problem: dialog checks inside the smoke run never ran. The smoke deadline fired in that phase each time.
- Cause: the checks went out through `Dispatcher.BeginInvoke` at `ContextIdle`. A modal dialog starves that priority. The posts waited while the modal call blocked.
- Fix part 1: one overall deadline lives in Core as `SmokeDeadline`. A timer writes one `run.log` line with the current phase name. The run then stops with a failure code.
- Fix part 2: the smoke window opens as a non-modal window.
- Fix part 3: dialog decisions live in Core. The prompt window OK decision stands in `TryAccept`. The smoke path calls the Core decision and never opens a modal dialog.

## Prior-version installers for proofs

- Need: a rollback proof needs a current installer and a prior installer from one tree.
- Fix: the packaging script takes a `-Version` stamp. `build-setup.ps1 -Version 2.6.8` builds the prior Setup from the same tree.
- Fact: the stamped prior Setup installs the tree binaries. Its Apps & Features record reads the stamped version.
- Fact: the installer guard reads that record. The stamp is the value the guard sees.

## Proof drivers

- Trap: PowerShell `$HOME` is a read-only automatic variable. A driver that assigns to it dies at setup before any leg runs.
- Rule: proof drivers use a plain variable name for the scratch home path.
- Fact: a release check from a shared CI runner is unauthenticated. A shared runner address can hit the GitHub rate limit. The answer is then HTTP 403.
- Rule: a proof fails on that answer and names the cause. A proof never fakes a pass.
- Problem: a verify leg failed while the app verify passed.
- Cause: the driver fetched a second copy of `SHA256SUMS.txt` over the network. That fetch failed on the runner.
- Rule: a verify step reads the sums file the app wrote to disk. It does not fetch a second copy.

## Headless proof seams

- Problem: window flows cannot run in a headless CI job. A modal prompt can neither show nor wait there.
- Pattern: one hidden test flag per flow. The flags in use: `--crash-test`, `--update-check-test`, `--update-download-test`, `--first-run-test`.
- Shape: Core parses the flag. The shell runs the same Core decision the window uses. The shell runs the same completion code the window uses.
- Shape: the mode writes one `run.log` line per step. It exits with a firm code. Exit 0 means a definite answer stands.
- Rule: a test flag adds no behavior for real users.
- Fact: the app writes `SHA256SUMS.txt` into the updates folder beside the downloaded installer, before the verify step. Early code held the sums in memory only. An external checker can now verify the file from disk.

## Launch baseline

- Problem: one launch gives a false picture of startup cost. A single CI sample read 5512 ms.
- Fix: the baseline rests on 10 launches of the published program. The report holds the median of each measure.
- Numbers: startup median 2089 ms. Working set median 167.4 MB. Private memory median 68.3 MB. Source: a CI runner, not a retail machine.
- Shape: Core computes the median values. The driver only starts the program and counts the measurement lines.

## Log rules

- Rule: the log file name is `run.log`. The old name `musedesktop.log` is dead. The old file stays in place at the rename; no code deletes it.
- Rule: every line passes the scrubber before the write. One pure scrubber in Core serves all write paths.
- Rule: `DiagnosticLog` caps `run.log` at 1,000,000 bytes. A write past the cap rolls the file to `run.log.old`. One backup stands; the next roll replaces it.

## Big-file splits

- Fact: `MainWindow.xaml.cs` held 9,395 lines at the audit. It now stands as 28 partial-class files. The main file holds 936 lines.
- Proof: the split is a pure move. The class-body line count matches before and after. The diff of those lines is zero.
- Fact: `SettingsWindow.xaml.cs` and two more shell files split the same way.
- Rule: split by area. Prove the pure move first. A behavior change rides a later change, never the split.

## Settings

- Fact: schema 2 is the v0.9.0 marker. The field it guards is `FirstRunCompleted`.
- Fact: a schema 1 file has no such flag. Shared fields carry by name through the parse. A field the old file lacks takes its default.
- Rule: the 1 to 2 migration marks `FirstRunCompleted` true. An upgrader is not a first run. The step then stamps schema 2.
- Shape: one ordered migration chain lives in Core as `SettingsMigrations`. Load and import both run the chain after the parse and before the sanitize step.
- Rule: a file with a schema above the current one refuses the load and the import. The refusal speaks in plain words.
- Rule: an import writes a backup of the current settings first. A failed backup stops the import. No partial import stands.
- Fact: the settings file holds salted hashes only. No field holds a plain-text secret.

## Portable mode

- Rule: the WebView2 profile root follows portable mode. A portable copy keeps its profile inside the package.
- Rule: a portable copy never writes jump lists. The jump-list write targets a host file on every launch and profile change.
- Rule: a portable copy never runs the Setup updater. Its update check offers the new `.paf.exe` by name. It never offers the Setup installer.
- Fact: the launcher saves and restores two registry keys. The keys are the `musedesktop` protocol key and the Run key. The launcher removes the protocol key if the key stands empty at exit.
- Proof: a CI diff of the watched host spots runs before and after a portable run through the real launcher. No file or key outside the package tree changes. All writes stand under the package `Data` folder.

## Release shape and checks

- Shape: one Setup.exe, one `MuseDesktopPortable_<ver>.paf.exe`, and one `SHA256SUMS.txt`. No other assets.
- Rule: releases are tag-only. CI builds and publishes. No hand uploads.
- Problem: one version site lagged one release behind. `packaging/installer.toml` read 2.6.9 while both project files read 2.6.10.
- Rule: the preflight sweeps every version-bearing file before the tag. The sweep also checks the package contract. The sweep checks that every library the shipped binary imports ships beside it.
- Rule: verify the shipped files after the release. Download each asset again. Compare each hash with the release record.
- Rule: the release report carries the release page link.
