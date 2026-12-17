# DevTextTools — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/DevTextTools.
State: v0.9.0 pushed to main at `db0ed59`, read back verified.

## The big lesson

- The roadmap file was stale.
- The GitHub tree at v0.8.1 already held most roadmap items.
- The audit read the roadmap first and the tree second.
- Read the tree first next time.
- A roadmap describes intent.
- The tree describes fact.

## What the tree already had

- Fancy Unicode styles, Vigenère, YAML to JSON, XML both ways, TOML to JSON.
- Geometry, Ohm's law, GPA, and pace calculators.
- All date tools, the Timers GUI view, GUI file mode.
- PDF merge, split, and extract.
- Streaming file hashes.

## What was built new

- Substitution cipher encode and decode, with a key-from-keyword helper, in `src/ops/fancy.rs`.
- A new `dev-toml-peek` tool in `src/ops/devpack.rs`.
- Voltage divider, cone, trapezoid, and box calculators.
- A concrete slab estimator and a concrete block wall estimator, in `src/ops/morecalc.rs`.
- The streaming file hash now also computes SHA-512 in the same single pass, in `src/ops/files.rs`.
- CLI file mode: every tool accepts `--in <file>` and `--out <file>`, in `src/agent_cli.rs`.
- Known-answer tests in `tests/ops_tests.rs`.
- A file-mode end-to-end test in `tests/agent_cli.rs`.

## Traps

- Concrete estimators use standard published yields and joint sizes.
- Each tool states that in its description.
- An estimate is not a guarantee.
- The connector tree walk hit rate limits.
- The three asset binaries the build needs were fetched one by one.
- Screenshots and other cosmetic binaries were not fetched.
- The work copy lacks the docs screenshot images.
- Code and docs text are complete.
- Windows GUI behaviour stays Unverified.

## Docs

- CHANGELOG.md has the 0.9.0 entry in ASD-STE100.
- `docs/ROADMAP.md` marks v0.2 and v0.3 done.
- The ConvertDesk image item stays under "needs a decision", as the roadmap itself flags it.
