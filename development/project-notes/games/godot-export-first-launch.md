# Qualify exported Godot builds at first launch

[Project notes index](../README.md) · [Related Godot import evidence](godot-assetcheck.md) · [Android runtime verification](lunarfront.md)

## Developer lessons

- **Test the first real choice before creating fixtures.** An automated run can silently start a default profile, masking a broken menu path. Start in an isolated, empty data directory. Assert there is no active profile and no save. Trigger the same button a player uses and confirm it opens the intended scene. Test ordinary and opt-in entry separately. A debug-only world must stay unavailable in normal entry.
- **Compare actual resource values in the exported pack.** In a Godot 4.x export, the main menu loaded and the pack contained the resource paths, but the scene emitted script errors because expected packed-array values were empty. A source-only test and a file inventory both missed it. Assert expected array values or counts from both the editor build and exported package. Then wait for the selected scene to finish initialization and fail on script errors, not only on a nonzero process exit. This is an observed fixture failure, not a claim that all Godot exports lose arrays.
- **Separate package checks from playtests.** Record archive or executable identity, mounted resource checks, first entry and resulting save effects separately. For an APK, also record signature, alignment, ABI and permissions. If legacy badging fails, retain the result and check with the current Android SDK tool. Successful packaging does not prove touch, resume, audio, haptics or sustained frame pacing on a physical device.

This note records reusable checks from a December 2026 private fixture. It contains no private project links, build downloads or raw logs.
