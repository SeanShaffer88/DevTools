# Builds, Cache And Fixtures

Original operational note, version 1. Compare-DevBuild.ps1 captures explicit inputs/artifacts with SHA256 and supplied configuration/toolchain data. Capture does not execute configuration, rebuild a project, inspect all environment variables or prove independent reproducibility. Matching bytes establish identity; differences identify evidence to investigate.

resources/New-RegressionFixture.ps1 creates original inert PE/APK/addon/config fixtures in a new destination. fixtures/v1/fixtures.json records expected helper exits and hashes. The header-only DLL is for static reader tests and must never be loaded. metadata-only.apk is valid ZIP inspection data, not an installable or signed APK. Good/bad names refer only to the documented checker.

resources/Test-CacheCatalog.ps1 checks an explicit offline catalog's relative files, SHA256 and recorded source/version/license/provenance metadata. A hash match is not trust or a grant to redistribute dependencies. No network downloads occur. Register approved caches deliberately and retain upstream license notices. The bundled cache entry is an original inert test fixture, not third-party runtime binaries.

## Verify recorded media with a changing fixture

Use a dedicated test desktop and a synthetic window that changes between
known colors. Confirm that it is visible and changing before starting
capture. Keep personal windows, files, and notifications out of the test.
Run cropped and full-display recording separately. Verify the process exit
code, then decode the file with a separate local decoder. A save path, a
nonempty file, or duration in the container header alone is not a pass.
Check the decoded dimensions, time span, and expected motion near the end.
An existing output must retain its hash after a refused save.

Count source frames, frames turned into samples, samples sent to the
encoder, and dropped samples separately. A readback comparison is useful
only if the capture source delivers frames. Compare both readers on the
same frame and check the known marker pixels. Do not switch to a different
monitor to get a passing result. Compare encoder output duration with the
requested capture time as well as the motion. A held last frame can make
a short capture look long without preserving the ending.

These checks were exercised with short, silent synthetic Windows 11 x64
Snipit recordings during 0.42 qualification. They do not prove camera,
audio, mixed display scale, or sustained recording performance. A
software decoder control does not prove that display capture works.

- [Microsoft: Encode captured Windows frames to video](https://learn.microsoft.com/en-us/windows/uwp/audio-video-camera/screen-capture-video)
