# Purgeon

Cleanup and recovery boundaries for installed applications.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Purgeon)

## Developer lessons

- **Existing record:** keep [Purgeon's developer notes](../../../portableapps/docs/25-purgeon-developer-notes.md) as the detailed packaging and runtime case study.
- **Undo is conditional:** deletion and uninstall records are recoverable only where a suitable backup or recorded change exists. Do not label the whole operation reversible. Test dry-run and completed restoration with one owned target, a changed target and an unrelated sentinel; retain additions made after the original snapshot.
- **Identity and portability:** verify the executable/package inspected, ownership of registry and filesystem entries, and preservation of PortableApps Data on upgrade. For destructive checks use a disposable machine/profile and report what was only inspected.

## CI and coverage lessons — 2026-12-11

**Scope/evidence:** Purgeon PR [#129](https://github.com/SeanShaffer88/Purgeon/pull/129) at head `1cfefbc`, checked in GitHub Actions on `windows-latest` and `windows-2022`. [Build](https://github.com/SeanShaffer88/Purgeon/actions/runs/48853501532) and [Manual coverage evidence](https://github.com/SeanShaffer88/Purgeon/actions/runs/48853501502) both passed. This records that workflow head only; it does not qualify a release or clear the independent manual coverage review.

- **Install the formatter component.** Coverage auto-fix first failed because the pinned Rust toolchain did not include `rustfmt`. Add `rustfmt` to every toolchain installation that runs `cargo fmt`.
- **Use the evidence source for instrumentation metadata.** The Node manifest stores `instrumentationId`, while detailed settings live in `evidence.json`. Spreading `manifest.instrumentation` silently omitted those settings and made the report reject its instrumentation. Build combined settings from `evidence.instrumentation`.
- **Match the intended build script by path, not suffix guess.** A suffix-only match for `/src-tauri/build.rs` missed CI compiler argument forms. Configure the expected absolute path, normalize Windows slashes/case, compare source/cwd/manifest directory, and log the match. Verify the native collector reports no unknown mappings.
- **Keep PowerShell startup time separate from test assertion timeouts.** One Windows run hit `spawnSync`'s 30-second outer timeout during PowerShell/Add-Type startup; the assertions did not report a mismatch. A 60-second outer limit passed both Windows jobs while bounded inner waits and process cleanup remained in place.
- **Do not confuse evidence generation with coverage approval.** The Node-only stage is intermediate until native evidence is assembled. This head exported 56 native profiles across 36 Rust files with zero unknown mappings. Its Node-only slice measured 39.4% overall and 69.8% core against 70%/85% floors. A green evidence workflow does not approve the manual thresholds or independent review; inspect the combined artifact and keep the gate.
