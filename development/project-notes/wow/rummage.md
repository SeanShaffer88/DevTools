# Rummage

Bag snapshots, favorites/markers, and compact settings.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Rummage)

## Developer lessons

- **Trigger paths are distinct:** favorites, right-click clear, new-item retention, list vs bag grouping and saved filters should each be covered by a pure Lua case and a real UI action. Regress the exact settings dropdown interactions and narrow layout rather than relying on new-string presence.
- **Storage/test scope:** refresh only for the observed inventory and client events; stale alt/bank snapshots need a separate “last seen” notion. Review gain/loss and expiry with fixed times. Earlier hosted suites and GitHub/CurseForge publication were recorded; do not claim in-game coverage or ZIP parity unless the actual uploaded ZIP was exercised.
