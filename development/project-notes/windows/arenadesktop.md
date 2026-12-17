# ArenaDesktop

Windows shell, WebView2 bridge boundaries, and release tests.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/ArenaDesktop)

## Developer lessons

- **Existing record:** [ArenaDesktop developer notes](../../../portableapps/docs/26-arenadesktop-developer-notes.md) covers generated launchers, compiled banner verification, and packaging traps. Do not commit a generated launcher or infer runtime portability from staging-tree checks.
- **Application follow-up:** v0.27 documents forward-compatible settings loading with backup and per-profile migration; add old, malformed and future-schema fixtures, checking the next save preserves unknown fields. v0.28 documents origin-locked, opt-in page bridges and a no-injection rule. Use signed-out screenshots and approved scope for live markup checks.
- **Measurement:** the single launch record comes from an actual environment. Hosted-runner timings and screenshot automation are evidence for that specific executable, not signed-in workflow or device performance.
