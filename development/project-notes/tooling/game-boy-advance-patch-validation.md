# Game Boy Advance patch validation

User-owned ROM checks, mechanics verification, and patch handoffs.

[Project notes index](../README.md)

## Developer lessons

- Use an exact hash and revision of the original user-owned input; patched output is a separate file. Keep originals, save states and generated binaries out of DevTools. Use an authored test fixture when demonstrating tooling.
- Check boot, target values across entry/reset/save, and visual/game-state behavior rather than assuming same title = same ROM map. Verify both integrity and attachment accessibility before delivery; provide patch/checksum, not a copy of arbitrary original copyrighted material.
