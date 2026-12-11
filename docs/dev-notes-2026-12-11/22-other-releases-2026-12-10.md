# Other releases of 2026-12-10 — developer notes

Date: 2026-12-10.
Short notes per project.
Each project also has its own DevTools lessons file where one exists.

## BuffRadar v1.33.2

- Released and verified.
- Release: https://github.com/SeanShaffer88/BuffRadar/releases/tag/v1.33.2
- Crash and recovery fixes shipped.
- In-game behaviour stays Unverified.

## VeloEdit v1.1.5

- Released and verified.
- Release: https://github.com/SeanShaffer88/VeloEdit/releases/tag/v1.1.5
- Crash recovery keeps one record per open document in `data/recovery/`.
- Trap: `tests/Test-ReleasePreparation.ps1` hardcodes the current version.
- Every version bump must update that test.
- Skip it and Windows CI fails.
- The shipped shape includes an MSI, by repo precedent.
- Windows runtime stays Unverified.

## Sift v1.12.1

- Released and verified.
- Release: https://github.com/SeanShaffer88/Sift-File-Manager/releases/tag/v1.12.1
- Shape: Setup.exe plus `SiftPortable_1.12.1.paf.exe` plus SHA256SUMS.txt.
- Hash-verified by re-download.
- A real `.paf` install and a portable launch stay Unverified.

## LensText v1.2.0

- Released and verified.
- Release: https://github.com/SeanShaffer88/LensText/releases/tag/v1.2.0
- The first publish had two bundle defects.
- Both were fixed and the release was re-cut.
- Lesson: verify the bundle contents, not only the build.
- Verdict: do not bundle LensText in Snipit.
- Windows OCR stays the default engine.

## Snipit v0.41.0

- Released and verified.
- LensText ships as an optional engine.
- It is not bundled.
- Windows OCR stays the default.

## CalcDex v0.10.1

- Released and verified.
- Release: https://github.com/SeanShaffer88/CalcDex/releases/tag/v0.10.1
- Shape: Setup plus `CalcDexPortable_0.10.1.paf.exe` plus SHA256SUMS.txt.
- Decision closed: keep the own engine.
- Numbat stays an oracle only.
- No embedding.

## Godot-AssetCheck v1.1.0

- Released.
- Release: https://github.com/SeanShaffer88/Godot-AssetCheck/releases/tag/v1.1.0
- No assets, by design.

## NoWelcome v0.1.0

- Main at `94031d3`.
- SEAN verified v0.1.0 in game on WoW Forever, Interface 16001.
- The toc Author is SeanShaffer88.
- Lesson: a volunteered field proof from SEAN is the spec.
- Record it as verified, not as a guess.
