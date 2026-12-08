# World of Warcraft Addon Rules

- Follow `wow-addons/AGENTS.md` and its manifest. Match the exact target flavor and interface number; use Classic Forever `16001` only when that is the chosen flavor.
- Write Lua 5.1.5-compatible code. Do not use newer syntax or APIs without a verified compatibility fallback.
- Keep addon state local and namespaced. Do not replace Blizzard globals; use `hooksecurefunc` where appropriate.
- Never change protected frames or attributes during combat lockdown.
- Validate TOC ordering, interface metadata, XML, and Lua with the repository's static checks before packaging.
- Package only reviewed addon files. Exclude `.git`, credentials, temporary output, and unrelated files.
