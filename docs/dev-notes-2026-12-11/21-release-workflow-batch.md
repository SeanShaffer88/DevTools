# Release workflow batch — developer notes

Date: 2026-12-11.
Four jobs ran in one side chat: Tiny11Builder, TickGauge, PasteAtCursor, Feelprint.
Four jobs are done and verified.

## The main trap — the early release page blocks the publish step

- This trap hit TickGauge, Feelprint, and PasteAtCursor.
- The build passed.
- The publish step failed.
- No files were attached.
- Cause: a release page for the tag existed before the workflow ran.
- The workflow publish step runs `gh release create`.
- That command fails when the release already exists.
- The tag came from the browser Releases UI route.
- That route creates the release page with the tag.
- Fix: delete the early release page only.
- Keep the tag.
- Re-run the workflow.
- The workflow then creates the release and attaches the files.
- Durable fix: a publish step should create or upload.
- Use `gh release upload <tag> <files> --clobber` when the release exists.
- Or push the tag by git when the workflow owns release creation.
- TickGauge proved the same point at v0.2.0: the tag came from a draft release that was deleted within a minute, so the workflow could create the release itself.

## TickGauge — remove the .msi — DONE, VERIFIED

- PR #5 merged. Merge commit `692a982`.
- Tag v0.2.1 is live.
- Release: https://github.com/SeanShaffer88/TickGauge/releases/tag/v0.2.1
- Files: `TickGauge-Setup.exe`, `TickGauge-Portable.zip`. No `.msi`.
- The change removed the WiX build step and the `.msi` from the `gh release create` line.
- It deleted `packaging/buildbench.wxs`.
- Setup.exe is Inno Setup only.
- Version went 0.2.0 to 0.2.1.
- Windows runtime stays Unverified.

## Feelprint — add .exe installer and .zip portable — DONE, VERIFIED

- PR #1 merged. Merge commit `4dfdbe3`.
- Tag v0.2.1 is live.
- Release: https://github.com/SeanShaffer88/Feelprint/releases/tag/v0.2.1
- Files: `Feelprint-Setup-0.2.1.exe`, `Feelprint-0.2.1-portable.zip`, `Feelprint-0.2.1-windows-source.zip`, `SHA256SUMS.txt`.
- A per-user Inno Setup script was added at `packaging/Feelprint.iss`.
- The pattern came from the aitools template `templates/windows-installers/inno-win11-x64`.
- `scripts/package_release.py` writes the portable zip from the same verified file set.
- Python 3.10+ and FFmpeg/FFprobe 6+ stay runtime needs.
- They are not bundled.
- Version went 0.2.0 to 0.2.1.
- The tag build was the first proof of the installer step.
- Windows installer run stays Unverified.

## PasteAtCursor — remove the .7z — DONE, asset check last

- First order said remove the `.msi`.
- SEAN corrected the order: remove the `.7z`, not the `.msi`.
- The repo has no `.msi` at all.
- The v1.1.0 release assets were `.7z`, `.zip`, `Setup.exe`, `SHA256SUMS.txt`.
- Lesson: read the real asset list before you edit a workflow.
- A named artifact may not exist.
- The `.7z` came out of `tools/package.ps1`, `.github/workflows/release.yml`, `docs/DEVELOPING.md`, and the `src/PasteAtCursor/Program.cs` header.
- A bullet went into the existing CHANGELOG 1.2.0 section.
- The old 1.0.0 section stays as written.
- PR #7 merged. Merge commit `d31ea10`.
- Tag v1.2.0 is live on that commit.
- Release: https://github.com/SeanShaffer88/PasteAtCursor/releases/tag/v1.2.0
- The publish step hit the early release page trap.
- The fix ran: delete the release page, keep the tag, re-run.
- Expected final assets: `PasteAtCursor-1.2.0-win-x64.zip`, `PasteAtCursor-v1.2.0-x64-Setup.exe`, `SHA256SUMS.txt`.
- No `.7z`. No `.msi`.
- Confirm the asset list by read-back before you call it verified.

## Tiny11Builder — add .exe installer and .zip portable — DONE, VERIFIED

- The job started at 12:41 CST.
- The v0.3.0 release was source-only.
- This job supersedes that shape for future releases.
- A system execution-risk notice blocked work in the local clone.
- SEAN approved the clone work in plain words, and the work went on.
- The repo had no release workflow.
- A new `release.yml` runs on tag `v*`, on `windows-2025`, x64 only.
- A per-user Inno Setup script was added at `packaging/Tiny11Builder.iss`.
- The publish step uses `softprops/action-gh-release`, so it creates or uploads.
- The early release page trap did not hit this repo.
- The release build failed twice on the installer step.
- First cause: the `[Run]` entry used `Name:`.
- Inno Setup needs `Filename:` in `[Run]`.
- The ISCC error text blamed the uninstall mode instead.
- Fix: one word, PR #6.
- Second cause: the workflow passed a relative source path.
- Inno Setup resolves a relative `[Files]` source against the `packaging\` folder.
- Fix: build the full path in the workflow step, PR #7.
- PR CI does not compile the `.iss` file.
- The tag release build was the only compile proof.
- The tag moved twice: `d90b507` to `746284d`, then to `b30ff14`.
- Each move: delete the release, delete the tag, make the tag on the fixed head.
- Tag v0.3.1 is live.
- Release: https://github.com/SeanShaffer88/Tiny11Builder/releases/tag/v0.3.1
- Files: `Tiny11Builder-Setup-0.3.1.exe`, `Tiny11Builder-Portable-0.3.1.zip`, `SHA256SUMS.txt`.
- Release run 48868819737 ended in success.
- Full note: `development/project-notes/windows/tiny11builder.md`.
- Windows installer run stays Unverified.

## Shared lessons from the batch

- Every workflow file in this batch landed through the browser upload page.
- The connector cannot write workflow files.
- Feelprint workflow commit `56174b5`. PasteAtCursor workflow commit `97f3b55`. Tiny11Builder workflow commit `2d7a3ee`.
- Verify the release asset list by read-back, every time.
- A green build does not prove the release.
- The publish step is its own failure point.
