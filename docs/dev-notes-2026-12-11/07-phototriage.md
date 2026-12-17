# PhotoTriage — developer notes

> **Review:** Check that report paths cannot replace original files before scanning real photos. See [the verification checks](REVIEW.md).

Date: 2026-12-11.
Repo: SeanShaffer88/PhotoTriage, private.
State: complete project pushed to main at `e4d683a`, read back verified.

## What was built

- A photo duplicate tool in Python, standard library only.
- It groups duplicates by SHA-256 hash.
- It groups similar photos by header data.
- Keeper marks live in a `.phototriage.json` sidecar file.
- Reports: text and HTML.
- The `verify` command re-hashes the originals.

## Rules

- The tool never modifies an original photo.
- All state lives in the sidecar.
- A triage tool that can damage originals will damage originals one day.

## Next time

- Keep every write in the sidecar.
- Re-hash before you trust a group.
