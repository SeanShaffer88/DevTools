# BuffRadar

Secure WoW buff actions, profiles, shared data, and release verification.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/BuffRadar)

## Developer lessons

- **Combat lifecycle:** UI code cannot reconfigure protected actions in combat. The 1.29.2 change addressed collapsed-button/`/br growup` errors and restored click-to-buff after combat or death. For a real-client check exercise combat entry, exit, death/resurrection and safe re-entry to a dungeon; test taint separately from mocked Lua.
- **Settings and profiles:** opening a panel must not round loaded opacity, fade, mana or text values. Test non-round inputs, and ensure CLI and controls accept the same ranges. Older schemas need migration; preserve newer schemas and explain refusals instead of reporting a successful apply. Test bounded assignment tables at capacity: remove/update works, oversized plan is refused atomically.
- **Version boundary:** keep changelog and release ZIP details player-facing and separate from this note. Compare Git tag and published CurseForge ZIP and exercise the relevant WoW: Forever client. A source-defined default (such as spell ID) does not settle which spell a player meant; verify spell identity and class/client behavior. Label simulated raid screenshots as demos.
