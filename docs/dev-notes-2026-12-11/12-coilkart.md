# CoilKart — developer notes

> **Review:** Keep headless and device results separate, and check for local work before syncing. See [the verification checks](REVIEW.md).

Date: 2026-12-11.
Repo: SeanShaffer88/CoilKart, private.
State: complete first playable pushed to main at `381c318`, read back verified.

## What was built

- The repo started empty: README, LICENSE, and .gitignore only.
- The game is built in Godot 4.7.2.
- Track: Coconut Cove.
- Two routes: Coast Road is long, Cove Cut is short.
- Core mechanic: length. A long kart is faster and turns slower, and the tail drags.
- Drift builds a Coil Boost.
- Orbs, a 3-lap time trial, and per-route best laps saved.
- Input: touch and keyboard.
- Export presets exist for Android and Windows.

## Checks

- The headless suite passes.
- Android runtime and touch stay Unverified.
- No export was built.
- An export needs the 4.7.2 export templates.

## Traps

- A headless pass proves logic only.
- It does not prove feel, touch, or frame rate on a device.
- An empty repo is not a blocked repo.
- Build from the spec and the engine version in the brief.

## Next time

- Install the export templates before you promise an APK.
- Keep best-lap saves per route, not global.
