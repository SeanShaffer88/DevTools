# Oathbridge

Party-defense Android RPG and Godot touch/save checks.

[Project notes index](../README.md)

## Developer lessons

- **One tap initially advanced twice:** touch and its emulated mouse event both triggered the wave action. Funnel them through one intent; on Android verify a single physical tap advances exactly once, also after resume.
- **Formation tuning:** the controlled leader comparison held flank lineup and upgrades constant. Preserve the same pattern for shield/rogue tests; use event explanations rather than judging one uncontrolled win. Save/resume testing should preserve wave data, not just resume the menu.
- **Audio qualification:** an audio loop crash was fixed, but the handoff did not complete two actual music wraps on the exact candidate `build/v1/Oathbridge-1.0-debug.apk`. Check the file and interrupted test before repeating. A headless test and an emulator match do not clear physical Android/audio checks.
