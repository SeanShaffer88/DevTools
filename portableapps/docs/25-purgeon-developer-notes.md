# 25 — Purgeon Developer Notes: Problems, Solutions, Traps, and Fixes

Field notes from `SeanShaffer88/Purgeon`, December 2026. Purgeon is a
Tauri 2 / Rust + React Windows uninstaller. It ships a CrimsonInstall
Setup.exe and a real PortableApps.com `.paf.exe`. These notes record
every trap that cost time and every fix that held, across the P1 audit,
the top-7 batch, the PAF conversion, the banner fix, the hardening
batch, and typed-operations migration Batch 1 (v1.6.3 → v1.6.6).

Read the PAF sections with [`22`](22-appwrap-portable-launcher-lessons.md)
and [`24`](24-paf-failure-root-cause-and-shared-tooling.md). Those files
hold the shared tooling. This file holds the project record.

## PortableApps packaging

### 1. The wizard deletes the tree-side banner and compiles its own slot

The package tree held the correct custom banner at
`App\AppInfo\installer.bmp`. The shipped v1.6.4 portable still showed
the default PortableApps.com banner. The wizard deletes the tree-side
bitmaps. It compiles branding from the builder package slots.

Fix: after inert extraction of the pinned builder package, overwrite
`App\installer\PortableApps.comInstaller.bmp` with the drawn banner and
`App\installer\PortableApps.comInstaller.ico` with the program icon.
Hash both slots after the write. Stop the build if a slot is missing
or a hash differs.

Proof: the builder slot's default bitmap hashes to
`ee13539f3d66cc0592942ea1a4c35d8fd9af67b1a7f272d0d791931e6e9ce4eb`.
That hash proves the wizard compiles that slot byte-for-byte.

Verify the shipped file, not the tree. Extract the built `.paf.exe`.
Compare `$PLUGINSDIR\modern-wizard.bmp` against the source banner.
The two hashes must match. A preflight that looks for a tree path
inside the built file can never pass.

Draw the banner at the slot's native size: 328×628, 24-bit. A smaller
drawing (164×314) scales badly.

### 2. The PortableApps installer does not honor /S from the command line

The generated installer template runs `SetSilent normal`. A direct
`/S /D=<dir>` launch discards the switch. The wizard opens and waits.
The installer runs silently only through the PortableApps.com
Platform automated-install path. No package-tree change fixes this.

For tests and verification, take the payload by inert extraction.
Do not run the installer.

### 3. An installer archive never contains the empty Data folder

The staged tree holds an empty `Data` folder. The archive format
drops empty folders. The extracted layout has no `Data` folder.
Create it after extraction. Then check the payload executable.

### 4. PowerShell variable names are case-insensitive

The build script took a `-Packer` parameter and later set a local
`$packer`. The two names are one variable. The local write corrupted
the parameter. Rename one side. Purgeon renamed the local to
`$packerPath`.

### 5. Portable data must resolve to the package Data folder

Code that hardcodes `%LOCALAPPDATA%` breaks the portable contract.
Settings and sign-in state do not travel. An upgrade that replaces
`App` loses the data. In a PortableApps layout, resolve the data root
to `<package>\Data\<App> Data`. Keep settings, backups, and WebView2
data there. The installer rules protect it:
`RemoveAppDirectory=true`, `RemoveDataDirectory=false`,
`RemoveOtherDirectory=true`.

### 6. Do not fake a PAL launcher

Purgeon has no app-owned registry state to clean up. Its root
launcher is a copy of the program executable, not a PortableApps.com
Launcher binary. The package says so. Cleanup is the installer
upgrade rules plus the app-side Data routing. Do not invent registry
cleanup sections to satisfy a checker. State the real design and
prove the parts that exist: payload present, launcher byte-identical
to the payload, upgrade rules correct, banner compiled in.

### 7. Pin every packaging input

Pin the PortableApps.com Installer by version and SHA-256 (3.9.26 in
this project). Pin the project installer the same way. Verify each
download before use. A builder that fetches "latest" is not
repeatable.

### 8. Hand-rolled per-project build scripts diverge

Purgeon hand-rolled its `build-paf.ps1`. Every project did. No two
copies match, so each fix lived in one repo only. The banner fix
above is one example. The shared DevTools tooling now exists for
this reason. New work uses it. See
[`24`](24-paf-failure-root-cause-and-shared-tooling.md).

## Release flow and CI

### 9. Tag-only releases, minted through a placeholder

The connector cannot create tags or releases with assets. The proven
route: publish a placeholder release in the GitHub UI to create the
tag, delete the release object, keep the tag. The tag workflow then
builds and publishes the real release. Never hand-upload assets.
The release is not done at publish. Verify it after CI finishes.

### 10. The artifact self-check flakes; read the steps before the code

The build job uploads its artifacts, waits, and re-downloads them as
a self-check. GitHub's artifact service answered "Artifact not found
for name: Purgeon-windows" three times across two PRs. Every code
step had passed. The job steps list shows the truth in seconds: all
green until the re-download step. Re-run the failed jobs only. Do
not debug code that did not fail.

### 11. The installer lifecycle step flakes on timing

The disposable-runner lifecycle step failed once with "Installed
version 1.4.2 differs from 1.6.4". A re-run passed with no code
change. A step that passes before and after, on the same head, is a
flake until evidence says otherwise. Record it as a flake. Do not
change code to chase it.

### 12. A zero-timeout check on process teardown is a race

One test waited for a child process with
`WaitForSingleObject(handle, 0)`. The call returned WAIT_TIMEOUT
(258) while the OS finished teardown. The same head passed and
failed on different runs. Fix the test, not the schedule: poll for
up to 5 seconds in 10 ms steps, then assert. A process still alive
after the grace period stays a real failure. Never re-roll CI on a
coin-flip test. Fix the race and push the fix.

### 13. Gate releases on a dependency audit

The release workflow runs `npm audit --audit-level=high` and
`cargo audit` as their own job. The publish job needs that job. A
red audit blocks the release. Warning classes print but do not fail.

Lockfile-only fixes clear most findings. `cross-spawn` 7.0.6 → 7.1.2
sat inside ESLint's existing `^7.0.6` range and fixed one critical
and two high advisories. A Rust lockfile patch update fixed five
more. No manifest changed. No new dependency arrived. Moderate
findings below the gate stay, and the notes say so.

### 14. Publish SHA256SUMS.txt from the verified manifest

Generate `SHA256SUMS.txt` in CI from the verified release manifest.
Verify the published release by re-download. Both binary hashes must
match the file and GitHub's API digests. Check the release is
Latest, not a draft, not a prerelease, and holds exactly the
expected assets. No portable ZIP may ship.

## GitHub tooling traps

### 15. The connector cannot write workflow files; the web editor stalls

Writes to `.github/workflows/*` through the connector return 403.
The GitHub web text editor stalled on one workflow edit for about
50 minutes and never saved. The upload page landed the same file in
about one minute. Rule for all projects: land files through the
upload page, one folder per batch, never the editor. Kill a browser
file-landing task with no commit after 15 minutes. Re-run it through
the upload page. No second editor attempt.

### 16. The connector cannot re-run jobs or create merge commits

The connector has no workflow re-run tool and cannot create a merge
commit or force-push a rebase. Re-runs go through the signed-in
GitHub UI ("Re-run failed jobs"). Merge conflicts on a PR go through
the PR page's conflict resolver. The resolver took about four
minutes for a two-file conflict. Resolve locally first, test the
merged tree, then repeat the same resolution in the resolver. The
local run proves the content. The resolver lands it.

### 17. push_files takes plain text, and argv has a size limit

Passing base64 content to `push_files` writes the base64 into the
repo. Pass raw text. Large files fail through the command line: one
argument past about 128 KB dies with "Argument list too long".
`package-lock.json` and `Cargo.lock` both cross that line. Use the
snapshot route instead: `github push-files --source-dir <dir>
--paths-file <file>`. It reads the files from disk and takes many
files in one commit.

### 18. A connector file read can be stale

One `get_file_contents` read returned content that did not match the
commit. The raw file at the exact commit SHA held the truth. Verify
a disputed file at its SHA before you act on the read.

### 19. Read CI state from the public API

`GET /repos/<owner>/<repo>/commits/<sha>/check-runs` returns every
check name, status, and conclusion without auth. The job endpoint
lists each step and its conclusion. This is faster and more reliable
than browser CI pages, and it names the exact failed step.

## Typed-operations migration

### 20. Shrink renderer primitives one family at a time

The audit found the webview holding raw primitives: `run_ps`,
`exec`, `run_command_line`, `launch`, and unguarded file reads. No
injection hole existed, but the renderer was fully trusted by
design. Batch 1 moved the registry family, service configuration,
and the admin check into typed native operations
(`registry_query`, `registry_write`, `registry_export`,
`registry_import`, `service_config`, `admin_check`). Later batches
take the read-only query scripts, the remaining exec tools, the
mutation scripts, and launch/file binding. One family per batch.
Each batch keeps every existing result shape, so callers keep their
error text and outcomes.

### 21. Mutations use single-use prepare/execute plans

A typed mutation captures the prior state at prepare time. At
execute time it checks the caller SID and the captured state again.
It writes, then reads the result back. A plan runs once. This
pattern replaced direct `reg.exe` writes without changing any
caller's contract.

### 22. The exec allowlist is the migration proof

The native `exec` command accepts only an allowlist of basenames.
After Batch 1, `reg.exe`, `sc.exe`, and `net.exe` left the list,
and no production call site names them. The allowlist is the
checkable proof that a family moved. Search call sites, not script
text: PowerShell scripts still name `sc.exe` and `reg.exe` inside
script strings for later batches, and a text search alone reads
that as a failure.

### 23. Match the guard to the operation, not only to the path

The native protected-key test guards key deletion and import
deletion sections. It does not guard value writes. Five live flows
write values under `Microsoft\Windows\CurrentVersion` paths. A
path-only guard breaks those flows. The core keeps its own test at
scan-driven removal sites. Place each guard at the operation it
protects.

### 24. Some primitives stay, by design

Uninstall command lines are dynamic. The handler re-reads fresh
inventory and runs the stored command; it must never run a
renderer-supplied string. `run_command_line` stays for that one
purpose. The update download stays on Invoke-WebRequest: a native
transport changes system proxy behavior and needs a new dependency.
That trade stays an open decision for the owner. Do not
"modernize" a primitive whose behavior is the contract.

## Code traps

### 25. An unreachable variant that routing can reach is a crash

Two `unreachable!()` arms covered an operation variant the router
could deliver. Both the confirmation-text path and the execute path
panicked on it. Return a clean error instead, and return it before
the executor, the journal, or delivery runs. Add the regression
test in the same change.

### 26. Audit every swallowed error; sort by who sees the failure

The hardening batch audited every empty or swallowing catch site.
Five user-visible failures now surface through the app's existing
error patterns: a failed Store-page open, a failed update download,
a failed migration export, a failed Explorer open, and failed
settings reads. The rest were bookkeeping. Those sites kept the
swallow and gained a short intent comment. The rule: a failure the
user can act on must reach the user. A failure that changes nothing
must say why it changes nothing.

### 27. Raise password KDF strength without breaking old data

New backup manifests use PBKDF2-HMAC-SHA256 at 600,000 iterations.
The iteration count sits in the manifest header. Manifests written
at 100,000 iterations stay readable and are not rewritten. Store
the parameter with the data. Read old data forever. Never migrate
user data on read.

### 28. Long paths need both the manifest and the guard

The manifest declares `longPathAware`. The native path guard
accepts the `\\?\` spelling of an ordinary drive path. Every
existing refusal still applies to both spellings: traversal,
alternate data streams, reparse points, protected trees, DOS device
names, and UNC/device paths. Accepting a new spelling without
re-applying every refusal opens a bypass.

### 29. Resolve system tools from the system directory

`%SystemRoot%` is an environment variable. A process can inherit a
forged one. Resolve `powershell.exe`, `cmd.exe`, and the other
system tools from the operating system's system directory instead.
Do not build tool paths from inherited environment values.

### 30. Second instance means activation, not a message

Launching the app while it runs brings the running window forward,
restored from the tray or a minimized state, through a named event.
The "busy" message remains only for a data directory held by
something else. A message that tells the user to do what the app
can do itself is a defect.

## Release bookkeeping

### 31. A version bump touches more files than you expect

The version lives in `package.json`, `package-lock.json`, the core
package's `package.json` and README, `src-tauri/Cargo.toml`,
`src-tauri/Cargo.lock`, `src-tauri/tauri.conf.json`,
`packaging/installer.toml`, the portable asset name in the README,
`docs/INSTALL.md`, and `PORTABLE.txt`, plus test fixtures that name
the portable asset. Mirror the previous release PR's file set. It
is the checklist. The changelog's Unreleased section becomes the
new version section at release time. Release notes hold only the
new version's notes.

### 32. Verify the live head before you build on a local tree

A stale local clone builds the wrong code with full confidence.
Check the local tree against the live GitHub head first. Refresh
before work, not after a failed build.

### 33. CI green is not runtime proof

Every claim in these notes about Windows behavior that only a real
machine can prove stays Unverified: the new native operations, the
banner as rendered, install and upgrade with Data kept. CI proves
the build, the tests, and the package contents. It does not prove
the desktop run. Label the difference. Never trade the label for a
shorter report.
