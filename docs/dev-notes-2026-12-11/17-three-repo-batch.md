# Three-repo batch — developer notes

Date: 2026-12-10 to 2026-12-11.
Repos: sys-resource-gov, Tiny11Builder, TickGauge.
State: all three merged, then all three released on 2026-12-11.

## Releases

- sys-resource-gov v0.4.0. Wheel and sdist attached by hand. https://github.com/SeanShaffer88/sys-resource-gov/releases/tag/v0.4.0
- Tiny11Builder v0.3.0. Source only, no assets. https://github.com/SeanShaffer88/Tiny11Builder/releases/tag/v0.3.0
- TickGauge v0.2.0. Tag-only; CI built Setup.exe, Setup.msi, and Portable.zip. https://github.com/SeanShaffer88/TickGauge/releases/tag/v0.2.0
- Merge commits: sys-resource-gov `41f983a`, Tiny11Builder `db9dbdd`, TickGauge `4b685cc`.

## sys-resource-gov — the macOS lesson

- The fix work added dependable limits, `--json`, and macOS CI.
- macOS needed six fix rounds.
- Round faults: test paths, /proc-only sampling, the memory cap, the watch token, and timing.
- Final finding: macOS refuses all memory-cap forms.
- The kernel returns error 22.
- So `--mem` fails before launch on macOS, with the reason stated.
- CPU, watch, and info still work on macOS.
- Lesson: probe a platform limit before launch.
- Fail with the reason, not mid-run with a crash.
- Lesson: a platform that cannot do a thing is a fact, not a bug.
- Record the fact in the tool output.

## Tiny11Builder

- The GUI and CLI now share one Core BuildPlan.
- Commands: inspect, plan, build.
- Trap: the local tree held 2 edits that looked real.
- A `git diff -w` showed line-ending churn only.
- The content matched live main `d36ee48`.
- Lesson: run a whitespace-blind diff before you call an edit real work.
- The Windows VM proof stays Unverified.

## TickGauge

- Fixes: concurrent bounded pipe drain, cancel with tree kill, an atomic collision-safe store, secret redaction.
- The v0.2.0 release shipped an MSI and a plain zip.
- That shape conflicts with the standing Setup plus `.paf.exe` shape.
- The conflict stayed open as SEAN's call.
- File 21 records the fix that followed: the .msi came out in v0.2.1.
- The Windows packaged proof stays Unverified.

## Batch lessons

- A brief can hold push, merge, tag, and publish.
- The hold governs until SEAN lifts it by name.
- The standing always-ship rule does not lift a brief hold.
- Local clones carry stale `origin/*` refs.
- "Commits ahead" overstates the gap.
- A dirty working tree is the hard proof of local-only work.
