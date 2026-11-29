# Android games

Original offline delivery playbook. This is a project workflow, not an engine/export-template bundle or device certification.

## Choose a bounded vertical slice

Choose Godot for scene-based development, a game framework for specialized simulation, or Compose Canvas for modest UI-centric gameplay. Prototype one playable loop on a target device before adding engine layers. Define orientation, graphics backend, ABI set, touch gestures, controllers, audio focus and pause/resume. Consult canonical [Godot](../../godot/README.md) and [Kotlin](../../kotlin/README.md) material; engine/export-template versions must agree.

Intake includes frame budget, minimum device class, thermal behavior, monetization, offline launch, save retention and asset rights. Separate fixed-step simulation from rendering and input sampling. Translate touch/controller events into domain actions. Seed randomness and identify replay/simulation versions; desktop determinism does not automatically extend across different devices.

## Build architecture and assets

Use simulation, scenes, Android platform adapters, source assets, exported assets and replay fixtures as boundaries. Keep source attribution and export settings beside asset families. Bound texture sizes, audio memory, load concurrency and initial download size. Keep save writes crash-safe and migrations transactional. Avoid recurring disk or network work in the render loop.

Use the project's pinned export preset or verified Gradle wrapper tasks. Command names and flags depend on the actual engine version; inspect local help instead of inventing a generic export command. Offline preparation includes engine binary, matching templates, SDK/JDK, plugins and licensed assets. An editor that opens a scene is not evidence of an offline Android release export.

## Verify failure and accessibility

Test simulation rules and replay outcomes independently. Then test multiple pointers, touch cancellation, app switching, surface recreation, rotation where supported, headset changes and interruptions on the actual authorized device. Measure frame-time percentiles, memory after repeated scenes, thermal throttling and loading stalls on representative low-end hardware. A desktop preview does not establish mobile GPU support.

Provide scalable text, readable contrast, non-color-only cues, motion controls and alternatives to precision gestures. Keep audio/haptic controls independent. Test save interruption and previous-version migration without overwriting the only user copy. Keep mock, emulator and physical evidence separate.

## Release

Require signed artifact inspection, ABI/backend matrix, offline launch, suspend/resume, versioned saves, attribution and rollback. Review network behavior, consent and lifecycle cost before adding monetization SDKs. Store requirements change and must be checked for the actual release. Use [the game acceptance contract](../templates/android-games/acceptance.md), recording serial, engine/template versions, measured budgets and every unrun gate.

## Native Java simulation lessons (Cosmunch, 2026-11-29)

These original implementation notes generalize one small game; they do not supply
its private source, assets, README or runtime evidence. Provenance:
[Cosmunch PR #1](https://github.com/SeanShaffer88/Cosmunch/pull/1), source commit
`947a95b35ae519876e110973c2ca942c577eba50` (private repository; access required).
The reusable prose here is original DevTools material under `development/LICENSE`;
this grants no rights to the referenced game's source or assets.

- Keep deterministic rules in a plain Java model that can run under the desktop
  JDK without Android classes. Let the Activity/Canvas adapter own drawing, input,
  lifecycle and persistence calls. Test model state transitions independently;
  passing those tests does not verify Canvas rendering or touch handling.
- Keep lifecycle time accounting explicit. Stop foreground frame callbacks while
  paused, persist at a defined boundary, and reset the foreground time origin on
  resume so elapsed background time cannot also become a giant foreground step.
  Apply bounded offline progress through the same resource rules as live play.
- Route movement through adjacent waypoints, including already-empty or exterior
  cells needed for continuous travel. Reward actual edible material only once.
  Keep a bounded history for following body segments so selecting a new solid
  target cannot teleport the body across intervening space; check continuity and
  consumption at boundaries independently.
- Validate reconstructed save state against the allowed consumed-material prefix
  and current progress before accepting it. Check finite values and coherent
  cross-field bounds as well as individual ranges; a syntactically valid save can
  still describe an impossible simulation state.
- Cap offline time and the actual material still available. Advance the saved
  accounting watermark even when rewards saturate, then verify that applying the
  same timestamp twice awards nothing. Exercise a world that has material left:
  an exhausted world can hide a broken time cap.
- When an accelerated mode (Frenzy in this source) subdivides elapsed time, require
  every iteration to consume positive time or terminate. Handle an epsilon-sized
  remainder explicitly so rounding cannot leave a loop that makes no progress.

### Recorded scope and verification limits

The source used JDK 21, Android compile/target API 34, minimum API 26 and Build Tools
36.0.0 with direct `javac`, D8, `aapt2` and `zipalign`; no third-party runtime was
shipped. This is one verified build configuration, not a current Play submission
recommendation or a general substitute for the project's configured build system.

The project model harness passed 14 checks (exit 0). A scripted first world took
212.4 simulated seconds and six ordinary purchases. An independent affordability
boundary mutation correctly failed (exit 1) and the isolated copy was restored.
A non-exhausted world-100 scenario passed the two-hour offline cap and repeated
application/idempotence assertions (exit 0). Build, signing, offline
`Test-AndroidArtifact.ps1` and `Get-AndroidDiagnostics.ps1` checks exited 0. The
signed APK was 37,341 bytes, declared no permissions and contained no native
libraries; SHA256:
`03C9579B45726FB64B09AFE6A3281C6D58DC1E849415D7FE051BC25E4983BDEC`.
Independent source/artifact review reported no open findings. These are retained
project results at the pinned revision; the documentation harvest does not rerun
the app build or copy private raw logs.

At this verification checkpoint runtime qualification was unperformed: the initial
default emulator lacked AEHD,
a software fallback failed to boot, and an installed API-36 AVD referenced a
missing system image. Emulator/AVD file presence therefore did not establish a
runnable test target; other configured targets require their own readiness checks.
No rendering, input, lifecycle runtime, physical Galaxy S24
Ultra performance, thermal, audio, haptic or accessibility qualification is claimed.
