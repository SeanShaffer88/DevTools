# Tiny11Builder

Windows image builder with a WinUI 3 front end.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Tiny11Builder)

## Developer lessons

- **Base branch:** the work branch is `winui-preview`, not `main`. Check the live branch before you start.
- **App shape:** WinUI 3, `net8.0-windows`, self-contained. The version sits in the `.csproj` file.
- **Start state:** the repo was source-only. It had no release workflow. The only workflow was `build.yml` with test, portable-test, and package jobs. Those jobs upload CI artifacts only. The README said the fork publishes no binaries.

## Release workflow notes — v0.3.1 (2026-12-11)

- **Scope and evidence:** Tiny11Builder v0.3.1 release, GitHub Actions, 2026-12-11. Release assets read back from the release page after publish. Release run 48868819737 ended in success.
- **Change:** add `.github/workflows/release.yml`. It runs on tag `v*` and on manual dispatch. It runs on `windows-2025`, x64 only. It reuses `scripts/package.ps1` for the portable zip. It adds `packaging/Tiny11Builder.iss`, a per-user Inno Setup script. The pattern comes from the aitools template `templates/windows-installers/inno-win11-x64`. The release also holds `SHA256SUMS.txt`.
- **Publish step:** the workflow publishes with `softprops/action-gh-release`. That action creates the release or uploads to it. Plain `gh release create` failed on three sibling repos on the same day when the tag came from the Releases UI. See the shared trap in the PasteAtCursor note.

## Trap 1 — an execution-risk notice blocks clone work

- **Symptom:** a system execution-risk notice stopped all work in the local clone. No run, build, or git action could run in that tree.
- **Fix:** SEAN approved the clone work in plain words. The work then went on.
- **Lesson:** record the approval. Name the tree and the work in the approval request. Do not treat a past approval for one tree as cover for a new tree.

## Trap 2 — Inno Setup `[Run]` needs `Filename:`, not `Name:`

- **Symptom:** ISCC stopped the compile at the `[Run]` entry. The error text said: "The [Run] section is not allowed in the uninstall mode. (UninstallRun)".
- **Cause:** the entry used the parameter `Name:`. Inno Setup needs `Filename:` in a `[Run]` entry. The error text points at the wrong cause.
- **Fix:** change one word, `Name:` to `Filename:`. Tiny11Builder PR #6.
- **Lesson:** read the parameters of the entry, not only the claim in the error text. `Name:` stays correct in `[Languages]`, `[Tasks]`, and `[Icons]`.

## Trap 3 — Inno Setup resolves a relative source path against the script folder

- **Symptom:** ISCC found no files. The build step passed a relative path for the staged app files.
- **Cause:** Inno Setup resolves a relative `[Files]` source against the folder of the `.iss` file. That folder is `packaging\`. ISCC looked in `packaging\artifacts\...` and found nothing.
- **Fix:** build the full path in the workflow step. Join `$env:GITHUB_WORKSPACE` with the relative path before you call ISCC. Tiny11Builder PR #7.
- **Lesson:** give ISCC full source paths only.

## Trap 4 — PR CI does not compile the installer script

- **Symptom:** the PR was green. The release build then failed twice on the installer step.
- **Cause:** `build.yml` does not compile the `.iss` file. Only the release workflow runs ISCC.
- **Lesson:** a green PR says nothing about the installer. The tag release build is the only compile proof. Expect fix rounds on the release run for workflow-only packaging work. Read the step log in the browser; the job-log API needs an admin token, and the connector has no log tool.

## Tag moves after a failed release build

- **Rule:** a re-run uses the same commit. A re-run cannot fix code.
- **Fix that worked:** delete the release. Delete the tag. Make the tag again on the fixed head. Do this after each fix merge.
- **Path here:** the tag moved `d90b507` to `746284d`, then to `b30ff14`.

## Final state

- **Release:** https://github.com/SeanShaffer88/Tiny11Builder/releases/tag/v0.3.1
- **Files:** `Tiny11Builder-Setup-0.3.1.exe`, `Tiny11Builder-Portable-0.3.1.zip`, `SHA256SUMS.txt`.
- **Still Unverified:** a run of the installer on a real Windows machine.
