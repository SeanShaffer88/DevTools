# Verify the repo exists live — developer notes

Date: 2026-12-11.
This is the most expensive lesson of the two days.
Read it before any local-tree work.

## What happened

- A local-tree audit found real, finished work in two local trees.
- One tree held a coherent sweep: all kits drop vendored `json.rs` and `sha256.rs` and use the shared in-repo `win-common` crate, PAIN_POINTS #53, 214 files.
- One tree held a complete never-pushed build: a Rust core plus a Tauri window app at version 0.11.0.
- Both GitHub repos return 404.
- The repos are gone.
- There was nowhere to push.
- The work had no live target from the start.

## The cost

- Time and tokens went into trees with no repo behind them.
- SEAN ordered the trees deleted.
- The local work is gone and cannot come back.
- The tracked goal record for one project still exists.
- Only the trees and leftovers were deleted.

## The rule

- Work starts from SEAN's live repo list.
- Verify the repo exists on GitHub first.
- Never start from a local tree alone.
- A local tree can be stale.
- A local tree can be a phantom: real files, dead repo.
- Before work on a local tree, run `~/workspace/tools/check-live-head.sh` against the live head.
- An exit 1 means refresh first.
- Every dispatch brief for tree work names the live-repo check.

## Traps that feed this fault

- A clean local tree proves nothing about the remote.
- A dirty snapshot tree is often old work that shipped by another route.
- Most pushes here go through the connector from snapshot trees.
- Clone `origin/*` refs go stale.
- "Commits ahead" overstates the gap.
- The hard proof of local-only work is a dirty working tree, checked against a live repo.

## Caution in the other direction

- A private repo can also return 404 to the public API.
- Confirm a repo is gone with the connector search too.
- A zero search result plus a 404 is proof.
- One 404 alone is not.
