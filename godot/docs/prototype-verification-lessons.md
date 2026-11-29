# Godot Prototype Verification Lessons

Original operational notes from the Mossy Roots prototype, November 29, 2026. Scope: Windows-hosted Godot 4.7.2 (`4.7.2.stable.official.ed1daf0bf`), Compatibility rendering, Windows x64 export and offline Android ARM64 debug export. This note contains no private project content or user data.

## Launch The Actual Engine

On the inspected host, the installed console wrapper failed with Windows `CreateProcess failed, error 193`, while the paired GUI engine executable successfully produced captured output with `--headless --version`. Use the actual executable with the existing `Invoke-DevBuild.ps1` helper and inspect its stdout, stderr, process exit code and artifact hashes. Wrapper failure alone does not establish that the paired engine is unusable. This is one observed installation, not a general Godot defect.

## Export Prerequisites Still Apply To Procedural Scenes

The Android export refused a project with no imported texture art until `rendering/textures/vram_compression/import_etc2_astc=true` was set in `project.godot`. After the targeted setting change, the existing templates and configured JDK/SDK produced the debug APK with exit 0. `Test-AndroidArtifact.ps1` reported offline manifest/alignment/signature validity. This does not prove device startup, gameplay, performance, or store eligibility. Do not start ADB for offline checks.

## Verify Actual Capture Dimensions

Requesting a 2340×1080 native window on a narrower desktop produced a screenshot clamped to 1920×1080. A filename is not dimension evidence. An isolated rendering `SubViewport` at 2340×1080 produced the requested framebuffer. Inspect the resulting image dimensions and visible layout. Offscreen rendering proves neither phone touch ergonomics nor physical device rendering.

## Drain Audio Before Rendering-Test Exit

A short-lived rendering harness initially emitted ObjectDB resource-leak warnings for generated WAV/audio-playback resources. Explicitly stop the owned players, clear their stream references, release the scene, and allow drain frames before quitting. The corrected smoke run exited 0 with empty stderr on this host. Preserve warnings until explained; an engine exit code of 0 alone is insufficient.

## Test Decisions, Not Policy Labels

For deterministic simulations, compare resolved actor/action traces and terminal state. Comparing full event dictionaries containing policy names can claim setup influence even when the executed decisions never differ. Check identical initial state/setup for identical results, then use controlled alternate setups and verify real decisions or final state differ. Keep playback timing outside the rule model.

## References And Limits

- [Godot 4.7 Windows export](https://docs.godotengine.org/en/4.7/tutorials/export/exporting_for_windows.html).
- [Godot 4.7 renderer overview](https://docs.godotengine.org/en/4.7/tutorials/rendering/renderers.html).
- Local helpers: `Invoke-DevBuild.ps1`, `Test-AndroidArtifact.ps1`, `ai_tools/tools/godot-test-harness/README.md` in this repository; read current help before use.

Original note uses the DevTools repository license. No third-party implementation was copied. Results are limited to the recorded engine/host and specific checks; no universal compatibility, power-loss durability, accessibility certification, or Android runtime qualification is claimed.
