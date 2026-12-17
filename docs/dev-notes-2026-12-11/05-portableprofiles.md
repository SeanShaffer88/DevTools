# PortableProfiles — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/PortableProfiles, private.
State: complete project pushed to main at `04409fb`, read back verified.

## What was built

- A launcher profile tool in Python, standard library only.
- Commands: check, new, convert.
- Convert works both ways between JSON and INI.
- Exit codes: 0, 2, 3.

## Traps

- A profile path can try to escape its folder.
- The tool rejects path traversal.
- A profile with no PAL cleanup gets a warning.
- A portable app must leave no trace on exit.
- Data stays in the package `Data` folder.

## Next time

- Test every new path input for traversal.
- Keep the cleanup warning loud, not silent.
