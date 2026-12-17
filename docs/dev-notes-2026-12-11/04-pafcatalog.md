# PafCatalog — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/PafCatalog, private.
State: complete project pushed to main at `f10a233`, read back verified.

## What was built

- A PortableApps package catalog tool in Python, standard library only.
- Commands: `scan` and `check`.
- Export formats: text, JSON, CSV.
- Strict mode exists.
- Exit codes: 0, 2, 3.

## Related knowledge

- The PAF format rules live in the DevTools `portableapps/` domain.
- Read file [20-paf-shared-tooling.md](20-paf-shared-tooling.md) before PAF work.
- Never invent INI keys.
- `[Format] Version` is 3.9.
- `PackageVersion` has exactly four numeric parts.

## Next time

- Check package rules against the shared DevTools validator.
- Do not copy rules into this tool by hand.
