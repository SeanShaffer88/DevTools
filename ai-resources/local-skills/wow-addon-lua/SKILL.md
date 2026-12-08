---
name: wow-addon-lua
description: Develop, statically check, and package World of Warcraft addons in Lua 5.1.5 / XML / TOC (Classic Forever 16001, Cataclysm, Retail) using DevTools WoW checks.
---

# World of Warcraft Addon Development (Lua 5.1.5)

## Contract
- Follow `wow-addons/AGENTS.md` and `wow-addons/manifest.json` (or `wow-addons/ai-bundle.md`).
- Support the target WoW flavor's exact `## Interface:` number (Classic Forever `16001` first when applicable).
- Write strict **Lua 5.1.5** (avoid Lua 5.2+ syntax like `goto` or `table.unpack` without fallback).

## Workflow
1. Validate `.toc` file ordering, `SavedVariables` declarations, and XML frame templates before testing in-game.
2. Avoid UI taint:
   - Never mutate protected Blizzard globals or secure frames in combat (`InCombatLockdown()`).
   - Use `hooksecurefunc` instead of replacing Blizzard functions directly.
   - Localize all helper functions and tables (`local addonName, ns = ...`).
3. Run DevTools offline static checks (`ai_tools/` TOC/XML/Lua checkers) and the pinned local Lua 5.1.5 binary (`tools/lua-5.1.5`) when present.
4. Package releases with the DevTools plan-first local ZIP packager (review the file list before creating the archive; never bundle `.git/`, secrets, or temp files).
