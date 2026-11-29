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

## Directional 2.5D Art Pipelines

The subsequent visual pass used offline authored RGBA atlases, Godot 4.7.2 Sprite3D billboards, and original terrain textures. Python 3.15.2/Pillow 13.0.0 authored aligned frames; Blender 5.3.0 exported an original textured root landmark as GLB. These tools are authoring dependencies, not shipped game runtimes.

- Fix a ground origin within every frame and map that pixel to the actor root. Test frame margins, root-transform isolation, known cardinal facings, camera orbit, and separate ground shadows. An initial body-origin mapping passed its algebraic check but clipped feet against the rendered floor; an actual render exposed the need for a foot-contact pivot. A correct atlas size or self-consistent formula does not prove correct pivots or directions.
- Eight 1024×1024 RGBA sheets represent 33,554,432 decoded bytes before mips/compression. This structural bound is not a measured GPU-memory result. Track diagnostic contact sheets separately and exclude them from playable exports.
- Nearest sampling/alpha discard can suit crisp character sprites, while ground textures need independently chosen UV density and mip/filter settings. The first integrated render exposed dense tiling/aliasing and foliage saturation that static asset checks could not reveal. Inspect matched before/after scene captures.
- Keep scene choreography and presentation-only pre-impact HUD state separate from deterministic commands. Compare the same setup under pause/speed/reduced-motion and muted-feedback modes; distinguish synthetic role-effect fixtures from a legal gameplay campaign.
- A generated image requested at a named size actually arrived at 1254×1254. Record decoded dimensions and hashes rather than trusting prompt text. Preserve the prompt and generation origin without claiming mathematical seamlessness or an invented third-party license.
- Blender procedural shader nodes are not automatically portable glTF materials. Export explicit UVs and embedded image textures, then inspect the asset in Godot. Keep `.blend` authoring sources in a directory with `.gdignore` so a consumer does not silently require Blender to import the game.

The authoring tools and static atlas budget above were observed on the recorded host. Actual scene import and visual inspection establish this case only; no Android performance, universal material compatibility, or subjective style equivalence follows from tool availability.

## Reference Links

- [Godot 4.7 Windows export](https://docs.godotengine.org/en/4.7/tutorials/export/exporting_for_windows.html).
- [Godot 4.7 renderer overview](https://docs.godotengine.org/en/4.7/tutorials/rendering/renderers.html).
- Local helpers: `Invoke-DevBuild.ps1`, `Test-AndroidArtifact.ps1`, `ai_tools/tools/godot-test-harness/README.md` in this repository; read current help before use.

Original note uses the DevTools repository license. No third-party implementation was copied. Results are limited to the recorded engine/host and specific checks; no universal compatibility, power-loss durability, accessibility certification, or Android runtime qualification is claimed.
