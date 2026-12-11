# PasteAtCursor

Same- and cross-volume copy/cut behavior.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/PasteAtCursor)

## Developer lessons

- **Staged output:** v1.1.0's engine stages copies before final names and cleans ordinary failure/cancel. Verify the packaged entry point, not just the file helper.
- **Cross-volume cut edge:** still test a batch with one omitted file, one valid copied file, and a collision. Confirm only sources with completed verified destinations are removed, cancellation retains remaining originals, and no temporary files are treated as final output.

## Release workflow notes — v1.2.0 (2026-12-11)

- **Scope and evidence:** PasteAtCursor v1.2.0 release, GitHub Actions, 2026-12-11. Release assets read back from the release page after publish.
- **Symptom:** SEAN ordered one archive out of the release. He first said .msi, then corrected the order to .7z. The repo had no .msi at all.
- **Lesson:** always confirm the artifact type against the live release before you edit. The live v1.1.0 assets were the .7z, the .zip, Setup.exe, and SHA256SUMS.txt.
- **Fix:** in `tools/package.ps1`, remove the 7-Zip lookup and hard fail, the .7z creation, and the .7z round-trip checks. The checksum list now covers Setup.exe and the .zip only. In `.github/workflows/release.yml`, drop `dist/*.7z` from the upload paths and the publish line. Add one CHANGELOG bullet to the existing 1.2.0 section in ASD-STE100; do not rewrite old sections. Update `docs/DEVELOPING.md`.
- **Regression check:** the v1.2.0 release holds exactly three files: PasteAtCursor-1.2.0-win-x64.zip, PasteAtCursor-v1.2.0-x64-Setup.exe, and SHA256SUMS.txt. No .7z is present. No .msi is present. Release: https://github.com/SeanShaffer88/PasteAtCursor/releases/tag/v1.2.0
- **Trap:** see the shared release trap below.

## Shared trap — a release made in the UI breaks `gh release create`

- **Scope:** every repo whose release workflow ends with `gh release create`. This trap hit three repos in one day on 2026-12-11: TickGauge, Feelprint, and PasteAtCursor.
- **Symptom:** the build steps pass. The publish step fails. No assets attach to the release.
- **Cause:** the GitHub Releases UI ("Draft a new release", then publish) creates the release page before the workflow runs. `gh release create` then fails because the release already exists.
- **Fix that worked three times:** in the browser, delete the release only. Keep the tag. Re-run the failed jobs on the same run. The workflow then creates the release and attaches the files. Proof: TickGauge run 48852051961 attempt 2; Feelprint run 48852587946 attempt 2; PasteAtCursor run 48853748090 attempt 2.
- **Durable fix:** make the publish step create-or-upload. Use `gh release upload <tag> <files> --clobber` when the release exists. Or push the tag with git and let the workflow own release creation. Do not make the release in the UI.
- **Connector limits:** the GitHub connector cannot write `.github/workflows/*` (403, no workflows permission). Workflow files land through the browser upload page only, one folder per batch. The connector has no release-asset upload tool and no tag-create tool. Tags go through the browser route.
