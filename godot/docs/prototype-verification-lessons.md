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

## Android Touch Ownership And Safe Layout

A subsequent Android-only UI pass used the same Godot 4.7.2 host/toolchain. The two presentation utilities separated pure safe-rectangle math from finger ownership; game rules, saves and audio stayed outside both. No new runtime dependency was introduced.

- Track a movement finger by index. An unrelated release must not cancel it; release/cancel by the owner must clear both direction and residual walking destination. Also clear pending world taps on menus, control replacement, focus loss, pause and battle transitions. A map-origin gesture that finishes over GUI still needs raw-path retirement because its unhandled release may never arrive. Include reused-index and drag-back-to-deadzone regressions.
- Preserve mouse emulation for ordinary GUI controls while excluding emulated mouse events from world travel, so one native tap cannot issue duplicate movement. Test real engine dispatch in addition to pure state transitions. Buffered synthetic input required an explicit flush in this host harness; direct callback tests alone did not establish GUI routing.
- Convert display-safe geometry through the actual window origin and viewport transform, then apply one centered uniform transform to HUD and 2D battle. For exact engine commit `ed1daf0bf`, root Viewport screen transform delegates to its final stretch/canvas transform; subtracting the window origin before inversion was verified against that source. Keep non-identity transform, asymmetric inset, invalid and non-finite fallback cases. Do not generalize the implementation detail to another engine version without rechecking.
- Large logical targets are not automatically Android dp-qualified. The tested design used 80-or-greater logical touch dimensions, paged setup/help/settings and selected-unit configuration, with all menu bounds checked at normal and enlarged text. Actual 1280×720, 2340×1080 and 3120×1440 framebuffer dimensions were inspected. Twelve render samples plus broader geometry checks are distinct evidence; do not label unrendered combinations as visually reviewed.

Observed verification: the final host UI harness executed 2,605 assertions with zero failures, and a separate legal campaign/Continue/pause/speed smoke completed; both exited 0 with empty stderr. An ARM64 debug APK exported successfully and passed offline manifest, alignment, signature, version and permission checks. These results do not qualify physical multitouch comfort, density, Android lifecycle, accessibility, frame rate or store eligibility. A valid APK can still retain a nonfatal template themed-icon reference diagnostic; preserve it rather than treating helper success as absence of warnings.

Sources: [Godot 4.7 touch indices and cancellation](https://docs.godotengine.org/en/4.7/classes/class_inputeventscreentouch.html), [input dispatch](https://docs.godotengine.org/en/4.7/tutorials/inputs/inputevent.html), [display safe area](https://docs.godotengine.org/en/4.7/classes/class_displayserver.html), and [the inspected engine source](https://github.com/godotengine/godot/blob/ed1daf0bf/scene/main/viewport.cpp). This is an original operational note; no project code, private content or test recordings are copied here.
## Recovery Transactions And Isolated Save Tests

Additional observations, December 3, 2026, on the same Godot 4.7.2 host:

- Keep a portable JSON recovery codec independent of game rules, files and clipboard access. Bound input bytes, nesting, nodes and JSON value types before serialization/parsing. Raw Base64 plus SHA-256 can detect accidental corruption; it provides neither authentication nor encryption. Model snapshots may contain StringName dictionary keys even when JSON only accepts string keys: convert at the owning validated save boundary rather than weakening a reusable codec's contract.
- Check both primary and backup for unsupported future versions before staging or rotating files. A transaction must preserve distinct old backup bytes on disk before moving the primary. Track completed moves and reverse only those moves on rollback. A failed rollback must retain recovery files and report their paths. If a verified commit succeeds but archive cleanup fails, return committed success with the retained-path warning; the UI must preserve that warning in a fully reachable view.
- Never run destructive persistence regressions in the application's real user directory. Preserving originals only in a process Dictionary is insufficient: an unhandled test error or runner timeout can destroy the only recoverable bytes. One observed legacy harness caused exactly this failure; the host save was not recovered. Require an explicit test flag, a distinct private test identity and refusal of preexisting test files before any write. Use isolated memory fault ports and a separate owned filesystem project for durable integration checks. A passing isolated test does not prove preservation of an earlier damaged live save.
- Compare the save's declared JSON representation, including its precision policy, when checking an exact roundtrip. Keep codec integrity, canonical model validation, durable commit, UI adoption and physical-device clipboard behavior as separate evidence gates. Clipboard writes can be void-returning requests; a host mock cannot establish an Android copy succeeded.

Observed isolated verification at this stage: 102 import/fault/filesystem assertions, 31 save assertions, and 48 checks consuming the actual packed module in an independent Godot project (47 codec checks plus a no-source-fallback assertion), all with zero failures and process exit 0. The earlier failed live-save harness remains a separate failed result, not superseded by these passes. These observations do not establish arbitrary concurrency safety, multi-file power-loss atomicity, Android device behavior or commercial results. No private save bytes or project implementation are included here.

## Runtime NavMesh Rebakes, New Classes and Scene-Text Transforms

Observed in a Godot 4.7.2 3D greybox prototype (December 2, 2026), Mobile renderer, headless runs on Windows.

- Rebaking a `NavigationRegion3D` at runtime over `CSGBox3D` geometry logs a warning that RenderingServer meshes had to be parsed at runtime, even with `geometry_parsed_geometry_type` set to static colliders. Replacing the CSG boxes with `StaticBody3D` + `BoxShape3D` + `MeshInstance3D` and parsing static colliders removed it; that also avoids runtime CSG work on phones. To make a door change the navmesh, remove the blocker node from the tree (`remove_child`) before the rebake call; a pending `queue_free` is still parsed.
- Set `agent_radius`, `agent_height` and `agent_max_climb` to multiples of the mesh's `cell_size` / `cell_height`, or every bake warns about rounding.
- A script that adds a new `class_name` is unknown to other scripts until the global class cache is refreshed. Running a test scene straight after adding one gave `Could not find type` parse errors and the run waited forever. Run `--headless --import` first, and give headless test runners a watchdog timer that quits with a failure code.
- `Transform3D(...)` in `.tscn` text lists the basis row by row. A hand-written spotlight tilt meant to point down actually pointed up; a test that reads `-global_transform.basis.z` caught it. Check camera and light directions in a test rather than by reading numbers.
- Kenney Blocky Characters 2.0 GLBs report a head mesh AABB of 8 units, so a merged mesh AABB overstates the model height (about 2.7 instead of about 2). Judge scale from a render, not the AABB.

## Android Debug Export: Stale JDK Path and aapt2 Badging

Observed exporting a Godot 4.7.2 Mobile-renderer project to an arm64 debug APK with the pre-built template (December 2, 2026).

- A JDK patch update (`jdk-21.0.13.102` to `.103`) left `export/android/java_sdk_path` in `editor_settings-4.7.tres` pointing at a deleted folder. Headless export then failed only with "Invalid Java SDK path in Editor Settings. Missing 'bin' directory!". Check that the configured JDK folder exists before blaming the preset.
- Without `application/config/icon`, the export still succeeds but logs `ERROR: No project icon specified`. Set an icon so the log stays clean.
- `Test-AndroidArtifact.ps1` passed manifest, alignment, signature and permissions, but the `badging` step exited 1: `aapt2 dump badging` reported `failed to read attribute 'android:required': attribute is not an integer value` on the template's `glEsVersion` `uses-feature`, after printing full badging output. This comes from the stock template's binary manifest, not project settings. The same APK then installed and ran on an Android phone (shelter, expedition, death and night cycle all played), so this finding did not block installation on that device. It is still a tooling finding, not proof for every device or for Play review.

## Collision-Safe Escort Trails And Camera Origins

Observed December 3, 2026, on Windows x64 with Godot `4.7.2.stable.official.ed1daf0bf`, Compatibility renderer, in an original 3D exploration prototype.

- Direct follower pursuit with an upward escape fallback can strand an escort beneath a roof. In this case, a bounded breadcrumb trail of the leader's collision-resolved body centers provided a traversable route out of the overhang. Keep the recruitment point and later samples at legal body centers; decorative upward offsets can put a waypoint inside a ceiling. Move followers through physical collision and stop at obstructed samples rather than teleporting through a closed route.
- Start the camera obstruction ray inside the player's collision-safe volume. A decorative aim offset can move its origin above a nearby ceiling, leaving the camera outside the room even when the obstruction query runs. Test the near-ceiling body position, resulting camera position, and unobstructed segment from body center separately from ordinary orbit views.
- Pair isolated overhang and ceiling fixtures with a complete route driven through actual engine input dispatch and physics. Fixture placement alone cannot prove a playable route. Keep teleported setup fixtures separate from the route that recruits all followers, exits the overhang, traverses the scene, reaches the destination, and resets the session.

Verified local evidence: the rendered scene harness reported **67 passed, 0 failed** (65 contract checks and two capture checks), with engine and runner exits **0** and empty stderr. Both captured framebuffers were **1600×720**, and their hashes were recorded in `DevTools/runs/20261203T183723886Z-cd2cf15a2a76473ca5d8089efed6e984/result.json`; that directory also retains `stdout.log` and `stderr.log`. The rendered invocation was `Godot_v4.7.2-stable_win64.exe --path . --fixed-fps 60 --resolution 1600x720 --position 40,40 --script tests/prototype_tests.gd`. A separate headless run reported **65 passed, 0 failed**, engine and runner exits **0**, and empty stderr in `DevTools/runs/20261203T183757603Z-251e9453ea22452c9e31905ba52ca7fb/`. Tests isolated focus behavior and allowed physics frames after relocating a static-body fixture; an earlier rendered fixture stall remains unexplained, and these passes do not establish its cause. This is fixed-step host input/physics and rendering evidence; it does not establish physical Android touch behavior, human control feel, frame rate, battery use, or universal camera/follower correctness. No private project implementation, README, assets, or recordings are copied here. This original note uses the DevTools repository license.

## Reference Links

- [Godot 4.7 Windows export](https://docs.godotengine.org/en/4.7/tutorials/export/exporting_for_windows.html).
- [Godot 4.7 renderer overview](https://docs.godotengine.org/en/4.7/tutorials/rendering/renderers.html).
- Local helpers: `Invoke-DevBuild.ps1`, `Test-AndroidArtifact.ps1`, `ai_tools/tools/godot-test-harness/README.md` in this repository; read current help before use.

Original note uses the DevTools repository license. No third-party implementation was copied. Results are limited to the recorded engine/host and specific checks; no universal compatibility, power-loss durability, accessibility certification, or Android runtime qualification is claimed.
