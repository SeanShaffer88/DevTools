# CtxDrop

Context-sensitive file actions, previews, and resumable jobs.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/CtxDrop)

## Developer lessons

- **Existing record:** [CtxDrop real-project lessons](../../../knowledge/project-lessons/ctxdrop.md) holds the detailed WinForms, localization, watch and release history. This entry adds more recent lifecycle checks without replacing it.
- **Watch feedback loop (0.19.0 → 0.20.0):** an action wrote a same-type file beside its input and the watcher treated that output as new work. Put watch outputs in a separate child folder, observe only the intended input level, and exclude the output path explicitly. Test a same-extension resize and files arriving while the rule is active, not just filter matching in isolation.
- **Interrupted drops (0.20.0 and PRs #54–55):** storing the dropped folder re-enumerated it after restart; store the resolved input list. Later, plain Resume could lose held inputs or rerun an uncertain action if the input changed. [PR #55](https://github.com/SeanShaffer88/CtxDrop/pull/55) holds uncertainty even when timestamps differ and retains deferred paths after normal completion. PR checks passed; no packaged Windows pass was established in that review.
- **Remaining durability edges:** source review of #55 found the pre-dispatch queue shrink before the replacement union. Kill a disposable process before dispatch with A held, B selected and C done. A and B must still be recoverable and C must not run. Protect a shared journal across GUI and CLI processes, not just threads. A Retry needs to disclose its effective output folder and reapply original-file review.
- **UI and media:** the compact action picker, settings split and appearance controls are already built. [PR #52](https://github.com/SeanShaffer88/CtxDrop/pull/52) added actual sample playback on main; test missing-codec fallback and release of file handles before Undo. [PR #56](https://github.com/SeanShaffer88/CtxDrop/pull/56)'s reviewed layout script writes roaming config; only run that version on a disposable profile. Assert the actual viewport after forced resize and test unforced first-open at scale. Source-contract tests are not playback or accessibility proof.
