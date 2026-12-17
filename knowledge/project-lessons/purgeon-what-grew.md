# Purgeon "What grew?" view: lessons

Date: 2026-12-16. Project record: ProjectHandbook, `projects/Purgeon-WhatGrew.md`.

## Lessons

- A snapshot-diff rule must hold in every output form. The Purgeon view refuses an incomplete scan with a plain error and shows no ranking. The compare module enforces the rule. The view cannot bypass it.
- Match the source tool semantics before you write the port. PurgeonDiskGrowth schema 2 folder names always use `/`, even on Windows. A port that guesses the separator from the root path ranks the wrong folders.
- A UI test harness can slice a component file by text markers. JSX or an early return inside the sliced range breaks the harness. Keep the harness range free of JSX. Render a mode switch inside the one main return.
- Put the pure compare in the core package. Give it a thin backend wrapper. Test the wrapper path, like the other disk modules.

## Traps

- The GitHub connector cannot write `.github/workflows/`. This slice needed no workflow file.
- The Rust gate cannot run on this Linux VM. There is no Windows MSVC target and no GTK library set for a host build. A slice with no Rust change can still ship on the JS gate plus `cargo fmt --check`. Record the limit. Do not claim the Rust gate passed.
