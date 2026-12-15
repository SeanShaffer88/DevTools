# AppWrap

Installer compiler, installer lifecycle, and PortableApps design.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/AppWrap)

## Developer lessons

- **Existing record:** [project developer notes](https://github.com/SeanShaffer88/AppWrap/blob/main/docs/DEVELOPMENT-NOTES.md) and [DevTools' launcher case study](../../../portableapps/docs/22-appwrap-portable-launcher-lessons.md) remain canonical for their subjects. Check the exact candidate commit: documentation, UI merge, CI and downloadable release are separate evidence.
- **Recovery and adoption:** early review found name-based process stopping and rollback that could hide a restoration failure. Verify the current implementation before assuming those bugs persist. Regress by running a second copy with the same name at another path, forcing an upgrade failure, and blocking restoration. Unknown installs must not be adopted without explicit identity evidence. A partially restored install must keep recovery data and report that it needs attention.
- **Release-sized migration check:** install a real prior package in a disposable Windows VM, seed settings, upgrade to the candidate without inventing a new destination, check exactly one valid uninstall entry, then test silent install and removal. Project import must preserve unsupported directives as findings, not execute foreign installer script or silently discard it. Use a known fixture before claiming compiler parity.
- **PortableApps trap:** the repository's release script is a product-specific packaging path, not a reusable customer backend. The reviewed script requires Setup-related inputs, assumes product identity/artwork and can clear its selected output directory in overwrite mode. For a future standalone PAF builder, stage only its own files; never reuse that clearing behavior. Setup and PAF should verify/retry separately; retain Data, verify relocation and distinguish a compiled package from proved portable runtime.
- **UI evidence:** DOM wiring does not exercise WebView2. For the classic editor verify the exact package, keyboard navigation, compact window reflow, mixed DPI, and generated preview before treating visual parity as proved.

- **Separate authoring recovery from installer rollback:** [the v1.13.0 editor shortcut](https://github.com/SeanShaffer88/AppWrap/blob/v1.13.0/ui/app.js#L971-L974) invokes the build path on Ctrl+S. A source-only check found that the shortcut does not prove a saved project. Route keyboard and menu Save through the same write, keep Build explicit, and report success only after the file write. Test interruptions with a disposable project and keep the last complete copy. Do not rerun builds or scripts during recovery.
- **Guide unsupported migrations:** [the roadmap](https://github.com/SeanShaffer88/AppWrap/blob/main/ROADMAP.md#switch-from-an-existing-compiler) calls for a shared review: import understood settings, otherwise guide the author from existing app files or read-only inspection. Show differences in install identity, location, shortcuts, settings preservation, and quiet commands. Do not guess unavailable settings, run imported build logic, or declare an untested upgrade supported.

## December 12–13, 2026: importer parity and installer qualification

- **Resolve scope before default paths.** [#101](https://github.com/SeanShaffer88/AppWrap/pull/101) preserves explicit LocalAppData destinations. [#102](https://github.com/SeanShaffer88/AppWrap/pull/102) resolves a literal `{autopf}` only after the entire Inno project declares its scope. Test both directive orders. Treat redirected folders, a previous install's actual location, and selectable scope as review items instead of equating a default with a runtime destination.
- **Preserve the filename filter while recursing.** [#103](https://github.com/SeanShaffer88/AppWrap/pull/103) keeps `*.txt` matching at each depth instead of taking every file in a subfolder. Compare selected files and destination layout to the original compiler, using matching and nonmatching files, nested folders, and extensionless files. In a seven-file Windows fixture, the corrected recursive `*.txt` picked three files, like Inno 7.1.1. Nonrecursive `*.txt`, recursive `*` and recursive `*.*` also matched. The 64 Windows importer/CLI tests and all four hosted checks passed. This does not establish short-name matching or upgrade parity.
- **Reproduce a refusal with the shipped packages.** The [Windows replay](https://github.com/SeanShaffer88/AppWrap/actions/runs/49017984204/job/150772566878) showed that Setup 1.13.0 refused a completed default per-user 1.12.0 install. Check the old payload, settings, receipt, journal and Installed Apps entry after refusal, not just the exit code. They were unchanged in that fixture. The [release advisory](https://github.com/SeanShaffer88/AppWrap/releases/tag/v1.13.0) covers that case only. A clean native wizard test remains a separate gate; static DLL import checks and hosted headless install do not substitute for it.

## December 13, 2026: upgrade fix and clean Windows 11 run

- **Scope and evidence:** [#105](https://github.com/SeanShaffer88/AppWrap/pull/105) (upgrade and rollback) and [#106](https://github.com/SeanShaffer88/AppWrap/pull/106) (static runtime), merged, not released. [Exact VM results](https://github.com/SeanShaffer88/AppWrap/blob/main/docs/VERIFICATION.md).
- **Missing runtime:** on Windows 11 without the VC++ redistributable, the published 1.13.0 Setup did not start (`VCRUNTIME140_1.dll` not found) and a candidate exited `0xC0000135`. `-C target-feature=+crt-static` in `.cargo/config.toml` fixed it. Hosted runners ship the runtime, so green CI never showed this. Check the built PE imports and start the Setup on a VM without the runtime.
- **Upgrade testing:** a predecessor built against the dynamic runtime needs it installed. Snapshot the clean VM first, run upgrades with the runtime, then restore and run the clean-machine check. Upgrades with the static build are still untested.
- **Uninstall in test scripts:** run the registered `UninstallString` image. The installed app executable has no package overlay and fails with `invalid AppWrap overlay magic`.
- **Scripts on stock Windows:** only Windows PowerShell 5.1 is present. No `ProcessStartInfo.ArgumentList`, `Kill($true)` or `utf8NoBOM`.

## Replay an installer progress sequence

**Problem.** In a Windows 11 rehearsal, the Setup bar showed 100% during integration. It also labeled a byte count as a count of entries.

**Check.** Replay a small, synthetic sequence for extraction, file writes, integration, and the final result. Advance from backend work only. Ignore late or malformed updates. Use the correct units. Reserve 100% for a confirmed successful result. On failure, do not display a completion state. Animation must not drive the state.

**Evidence.** [AppWrap draft #114](https://github.com/SeanShaffer88/AppWrap/pull/114) replays this order in the view and tests the reduced-motion rule. Run `node --test scripts/test-installer-actions.mjs scripts/test-ribbon-progress.mjs` in that checkout. The replay and a browser renderer check passed. This is not native install or uninstall proof. Keep a separate native test for the exact package.

For other projects, add one replay where a real event or terminal result was misread. Keep sample data synthetic. Add it to the existing project test command before adding a new runner.

## Verify the file after an MSI upgrade

An MSI exit code of 0 does not prove that Windows replaced an executable. In a Windows 11 x64 rehearsal, two different executables had the same FileVersion. The new MSI had a higher package version, but Windows kept the old executable. The upgrade replaced it when the test used an executable with a lower FileVersion.

1. Use a signed-off test fixture with the same install scope and component identities as the candidate. Record the installed file’s FileVersion and SHA-256 before the upgrade.
2. Run the exact candidate in a disposable Windows VM. Keep the verbose MSI log. After setup exits, check the installed file’s version and SHA-256 against the candidate. If the hash did not change, check the log for a file replacement decision.
3. Use the lower FileVersion case to qualify a normal forward upgrade. Keep equal-version replacement, rollback, and migration from an EXE as separate checks. Do not force replacement to make the normal upgrade test pass.

[Staged build used for the Windows rehearsal](https://github.com/SeanShaffer88/AppWrap/actions/runs/49338505472). This result is for the tested per-user MSI. It does not establish how every MSI handles equal-version files.
