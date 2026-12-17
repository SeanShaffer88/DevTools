# FrostVein

Portrait Android water-collection game; design and starter review only.

[Project notes index](../README.md)

## Developer lessons

- **Reuse the starter:** existing 2D scene, movement, proximity siphon, tank, deposit, day/night and tests are the base. The tutorial reviewed ends after the first purchase; extend it with the guaranteed marked-fish trip rather than replacing the baseline. Historical build scripts can regenerate scenes over hand edits. Read the existing starter docs and check what the exact checkout tracks.
- **Playable economy:** guarantee the opening pond and first deposit and give the first upgrade a visible payoff. When cold blocks one route, a different ungated source must remain worthwhile rather than require waiting. A source-calculated freeze window was not a playtest; verify a slow first-time route and a full night cycle before tuning.
- **Asset and Android traps:** staged reference media is not runtime content; package only selected, licensed, case-correct tracked assets. Inspect the exported APK's actual portrait safe areas, application ID, target SDK, version and signer. Preserve seeded saves through upgrade and do not uninstall to solve a signing mismatch.
- **Handoff:** the companion is a later automatic ordinary-water haul loop after a manual lesson. Test conservation (player + pet + bank) across pause/save and avoid taking quest items. Preparation did not establish a final scene, APK or phone run; keep tooling/test fixtures separate from player saves.
