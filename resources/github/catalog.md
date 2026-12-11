# Local GitHub resource catalog

This is a rebuilt minimal catalog, created on 2026-11-28 from the currently present local checkout. It does not restore the previous library. The previously recorded 100 repository captures and 19 pinned source snapshots are unavailable in the inspected local repository and backup locations; their hashes, licenses and verification cannot be re-established here.

Repositories are stored under `C:/Users/Sean Shaffer/Repo`. No source repositories were downloaded or reference code executed for this repair.

| Locally present repository | Remote | Inspected base commit | Scope |
| --- | --- | --- | --- |
| DevTools | [SeanShaffer88/DevTools](https://github.com/SeanShaffer88/DevTools) | `7029e550359fab6aeb42af4480550fb2c225f7bb` | Original routing metadata; linked files verified present |

## External development references

Upstream documents checked December 11, 2026. These are links for study. No code or assets were acquired, installed, or run.

| Job | Reference | How to use it |
| --- | --- | --- |
| Review code-generated 3D assets | [3DCodeVerse harness](https://github.com/gaoypeng/3dcodeverse/blob/main/harness/README.md) | Keep editable source; build, render, and check dimensions before accepting an asset. Adapt the review steps to the current engine. Upstream does not document a Godot target. Its [Apache-2.0 code and separately licensed datasets](https://github.com/gaoypeng/3dcodeverse/blob/main/README.md) have different terms. |
| Verify an agent handoff | [Cyclopsctl](https://github.com/OlaProeis/Cyclopsctl/blob/master/README.md) | Run the project checks and confirm the handoff advanced before starting the next task. Stop if it did not. The upstream implementation uses Cursor and its SDK; the handoff pattern does not require them. [MIT license](https://github.com/OlaProeis/Cyclopsctl/blob/master/LICENSE). |
| Report repository status | [forgeStat](https://github.com/OlaProeis/forgeStat/blob/master/README.md) | Compare its cached JSON snapshots and views of issues, pull requests, releases, and checks. Show the last update and individual signals instead of relying on a single score. [MIT license](https://github.com/OlaProeis/forgeStat/blob/master/LICENSE). |
| Review shell workflows | [dotfiles-coach](https://github.com/OlaProeis/dotfiles-coach/blob/main/README.md) | Learn from local analysis and dry-run review. Use synthetic history and keep real command history and generated changes private. Do not apply suggestions automatically. The README says MIT; verify the terms before reuse. |
| Split a large Rust file | [rust-split](https://github.com/owebeeone/rust-split/blob/main/README.md) | Study its source grouping for a move-only refactor. Preview in a separate copy and run the compiler and tests before accepting it. [Cargo metadata](https://github.com/owebeeone/rust-split/blob/main/Cargo.toml) lists Rust 1.95 and GPL-2.0-only; keep this an external reference. |

## Existing entrypoints

- [Toolkit declaration](../../toolkit.json) and [helper interfaces and limits](../../README.md): locally available helpers; read each helper's help before use.
- [Domain index](../../INDEX.md): routes to canonical topic libraries.
- [Development library](../../development/README.md): offline development resources and provenance rules.
- [WoW addon library](../../wow-addons/README.md): addon development resources; verify the actual client/API before reuse.

Presence and routing checks do not establish that every helper, source reference or runtime has been tested. Consult the owning domain's evidence, license and provenance before reuse; this catalog grants no redistribution rights. Private snapshots remain ignored by Git; only this authored catalog is included.
