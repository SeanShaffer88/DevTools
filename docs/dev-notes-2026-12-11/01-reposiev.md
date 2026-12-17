# RepoSiev — developer notes

> **Review:** Require a real Windows test run with no unexpected skips before calling the report verified. See [the verification checks](REVIEW.md).

Date: 2026-12-11.
Repo: SeanShaffer88/RepoSiev, private.
State: complete project pushed to main at `9d1207c`, read back verified.

## What was built

- A read-only Git repo attention report in Python, standard library only.
- Commands: `scan` and `inspect`.
- Flags: dirty, untracked, detached, no remote, no upstream, ahead, behind, stale.
- Output: text and JSON.
- Exit codes: 0, 1, 2.

## Decisions

- The tool never fetches.
- A fetch would change repo state and hide the true local state.
- The report shows the state as it is.

## Traps

- Stale `origin/*` refs make a repo look ahead or behind.
- Treat ref data as local data, not live data.
- Say so in the report when refs may be stale.

## Next time

- Keep the tool read-only.
- Do not add a fetch step for convenience.
