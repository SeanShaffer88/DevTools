# TickGauge (BuildBench)

Process benchmarks and trustworthy baseline records.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/TickGauge)

## Developer lessons

- **Baseline trap:** reviewed v0.1.0 source could save a run as a baseline despite child failure, emit extra text on a JSON command, and drain child pipes too late. Build qualification did not test the portable process on Windows. Recheck current source before assessing these findings.
- **Test:** first use a short controlled workload, known exit status, expected completion marker and timeout. Concurrently drain stdout/stderr; a failed, interrupted or incomplete run cannot replace baseline. Verify stable JSON separately from human text.

## Release workflow notes — v0.2.1 (2026-12-11)

- **Scope and evidence:** TickGauge v0.2.1 release, GitHub Actions, 2026-12-11. Release assets read back from the release page after publish.
- **Symptom:** the v0.2.0 release shipped three files: TickGauge-Setup.exe, TickGauge-Setup.msi, and TickGauge-Portable.zip. SEAN ordered the .msi out.
- **Cause:** the workflow held a WiX build step. The step built the .msi beside the Inno Setup installer.
- **Fix:** remove the WiX install and build step from `.github/workflows/release.yml`. Drop `TickGauge-Setup.msi` from the `gh release create` line. Delete `packaging/buildbench.wxs`; Setup.exe uses Inno Setup only, so the WiX source was dead weight. Update README and the project developer notes. Keep the true v0.2.0 history line. Bump the version to 0.2.1. Write the CHANGELOG section in ASD-STE100.
- **Regression check:** the v0.2.1 release holds only TickGauge-Setup.exe and TickGauge-Portable.zip. No .msi is present. Release: https://github.com/SeanShaffer88/TickGauge/releases/tag/v0.2.1
- **Trap:** see the shared release trap below.

## Shared trap — a release made in the UI breaks `gh release create`

- **Scope:** every repo whose release workflow ends with `gh release create`. This trap hit three repos in one day on 2026-12-11: TickGauge, Feelprint, and PasteAtCursor.
- **Symptom:** the build steps pass. The publish step fails. No assets attach to the release.
- **Cause:** the GitHub Releases UI ("Draft a new release", then publish) creates the release page before the workflow runs. `gh release create` then fails because the release already exists.
- **Extra harm:** TickGauge uploads no Actions artifacts. The built files died with the runner when the publish step failed.
- **Fix that worked twice:** in the browser, delete the release only. Keep the tag. Re-run the failed jobs on the same run. The workflow then creates the release and attaches the files. Proof: TickGauge run 48852051961 attempt 2; Feelprint run 48852587946 attempt 2; PasteAtCursor run 48853748090 attempt 2.
- **Durable fix:** make the publish step create-or-upload. Use `gh release upload <tag> <files> --clobber` when the release exists. Or push the tag with git and let the workflow own release creation. Do not make the release in the UI.
- **Connector limits:** the GitHub connector cannot write `.github/workflows/*` (403, no workflows permission). Workflow files land through the browser upload page only, one folder per batch. The connector has no release-asset upload tool and no tag-create tool. Tags go through the browser route.

## Calibrate benchmark thresholds before changing defaults

Use an unchanged run as a control. Repeat the same fixture, executable command,
and profile on one representative target. Then add a known slowdown inside the
fixture without changing its command or profile. Count false regression flags
for the control and detections for the slowed runs separately. Record the sample
count and run-to-run variation for each metric. An average and a tail percentile
can need different tolerances. Do not pick a product threshold from one
synthetic fixture.

In [TickGauge PR #6](https://github.com/SeanShaffer88/TickGauge/pull/6), the
[recorded Linux x64 trial](https://github.com/SeanShaffer88/TickGauge/blob/5a57d6e4a11a4aa4a6dafe8145bb0a1e2a4e956b/docs/DEVELOPER_NOTES.md#roadmap-evidence--2026-12-13)
used 20 unchanged runs and 20 runs with a controlled 20% slowdown. At the 5%
threshold, **18 of 19** unchanged comparisons flagged a regression, and **20 of
20** slowdown comparisons did too. The frame-time average varied less than
the tail metrics. This is evidence of noise sensitivity, not a Windows or game
performance result. The release threshold did not change.

When samples are missing or the commands are not comparable, assert that the
report is inconclusive and explains why. Shared renderers and passing
[hosted CI](https://github.com/SeanShaffer88/TickGauge/actions/runs/49182239662)
do not prove desktop and CLI parity on Windows 11. Compare the same saved
records through the installed desktop and CLI entry points. Check upgrade,
uninstall, retained data, and a portable move separately.

| DevTools helper | Use and limit |
| --- | --- |
| [Windows performance](../../../Invoke-WindowsPerformance.ps1) | Capture an owned workload or compare supplied metrics with a budget. An ETL inventory does not analyze the trace or supply missing metrics. |
| [Package inspection](../../../Test-Package.ps1) | Inspect package contents, hashes, and an expected architecture. It does not run the installed app. |
| [Installer test lab](../../../New-InstallerTestLab.ps1) | Generate a lab for installer checks. A generated lab does not show that Windows ran those checks. |
| [Data migration](../../../Test-DataMigration.ps1) | Use copied test data to check migration expectations. Run only a trusted plan; a fixture pass does not cover live data. |
