# ForeverAddonPack — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/ForeverAddonPack, private.
State: complete project pushed to main at `5ae8da6`, read back verified.

## What was built

- A WoW Forever addon tool in Python, standard library only.
- It checks, reports on, and packages addons.
- The package output is `<Addon>-<Version>.zip`.

## Rules

- The addon Interface value must be 16001.
- That value targets the Forever client.
- A wrong Interface value makes the addon dead in game.
- The tool does not lint Lua.
- In-game behaviour stays Unverified until a person runs it in game.

## Next time

- Check the Interface value first.
- Do not claim in-game proof from a headless check.
