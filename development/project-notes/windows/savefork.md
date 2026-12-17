# SaveFork

Non-destructive snapshots of local single-player saves.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/SaveFork)

## Developer lessons

- **Do not overwrite the source or sibling:** branch copies and compare bytes, keeping immutable originals and verified hashes. Golden Sun/mGBA support described in the next-step discussion was not proved by the byte-level synthetic demo.
- **Qualification:** identify exact emulator, save type and game revision, then use a disposable owned save for branch → play → save → capture → compare. Demonstrate original and sibling hashes unchanged before adding human-readable resource fields; golden demo data is not a playable save.
