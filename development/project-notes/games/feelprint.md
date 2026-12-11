# Feelprint

Video comparison calibration and source-pixel evidence.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Feelprint)

## Developer lessons

- **Previously fixed in a local validation branch:** stale frame marks, calibration across different frames, portrait panel sizing and playback labels. Map displayed positions to source pixels at each scale, and attach marks to exact frame timestamps rather than reusing stale alignment.
- **Evidence:** the real-footage experiment recovered a known 0.2-second shift and scaled travel against a transformed control. It was not an independent second build comparison. Five core tests and browser suites passed in that run; do not claim that the control and the source were separate games or publish their footage.
- **Tool fit:** use VideoToFrames for display-order images but obtain presentation timestamps separately for variable frame rate. Private fixtures, screenshots and the draft branch should stay local unless authorized.

## Release workflow notes — v0.2.1 (2026-12-11)

- **Scope and evidence:** Feelprint v0.2.1 release, GitHub Actions, 2026-12-11. Release assets read back from the release page after publish.
- **Change:** add a per-user Inno Setup script at `packaging/Feelprint.iss`. The pattern comes from the aitools template `templates/windows-installers/inno-win11-x64`. Add `scripts/package_release.py`; it writes `Feelprint-<ver>-portable.zip` from the same verified file set as the installer. `SHA256SUMS.txt` covers both zips and the exe.
- **Not bundled:** the runtime needs stay outside the packages. The installer does not bundle Python 3.10+ or FFmpeg 6+.
- **Regression check:** the v0.2.1 release holds Feelprint-Setup-0.2.1.exe, Feelprint-0.2.1-portable.zip, Feelprint-0.2.1-windows-source.zip, and SHA256SUMS.txt. Release: https://github.com/SeanShaffer88/Feelprint/releases/tag/v0.2.1
- **Trap:** see the shared release trap below.

## Shared trap — a release made in the UI breaks `gh release create`

- **Scope:** every repo whose release workflow ends with `gh release create`. This trap hit three repos in one day on 2026-12-11: TickGauge, Feelprint, and PasteAtCursor.
- **Symptom:** the build steps pass. The publish step fails. No assets attach to the release.
- **Cause:** the GitHub Releases UI ("Draft a new release", then publish) creates the release page before the workflow runs. `gh release create` then fails because the release already exists.
- **Extra harm:** TickGauge uploads no Actions artifacts. The built files died with the runner when the publish step failed.
- **Fix that worked twice:** in the browser, delete the release only. Keep the tag. Re-run the failed jobs on the same run. The workflow then creates the release and attaches the files. Proof: TickGauge run 48852051961 attempt 2; Feelprint run 48852587946 attempt 2; PasteAtCursor run 48853748090 attempt 2.
- **Durable fix:** make the publish step create-or-upload. Use `gh release upload <tag> <files> --clobber` when the release exists. Or push the tag with git and let the workflow own release creation. Do not make the release in the UI.
- **Connector limits:** the GitHub connector cannot write `.github/workflows/*` (403, no workflows permission). Workflow files land through the browser upload page only, one folder per batch. The connector has no release-asset upload tool and no tag-create tool. Tags go through the browser route.
