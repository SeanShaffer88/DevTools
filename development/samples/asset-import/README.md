# Offline Starter Asset Consumption

This original MIT fixture consumes [the starter assets](../../starter-assets/README.md)
with the saved Godot **4.7.2-stable** Windows editor. It does not install an SDK,
export a game, use an Android device, start a browser or play audio.

From DevTools with Windows, PowerShell 7 and Python 3.10+ available:

```powershell
pwsh -NoProfile -File development/samples/asset-import/Verify-AssetImport.ps1 -WorkRoot C:/Build/AssetImport
```

Choose a new absolute external directory whose parent exists. The script reuses
the acquisition verifier to reconstruct and hash-check only the saved editor
archive, extracts its exact executable names into the new owned root, verifies
the notices and copies the original assets/project. Preparation does not execute
archive content. Actual editor version/import/consumption commands use the
existing [zero-capability AppContainer runner](../isolation/README.md).

`verify.gd` loads 20 SVG and 8 PNG textures with decoded pixels/dimensions, 4 WAV
streams with duration/rate, and 3 glTF scenes with instantiated mesh surfaces.
The runner requires one explicit result with **75 assertions and 35 resources**,
no failures, actual process exit 0 and successful isolation/cleanup. Missing
results, script/import errors and incomplete counts fail. All logs, requests,
asset cache, editor notices and `verification.json` remain in the owned root.
The process deadline is 120 seconds per stage; no permission elevation or host
firewall/SDK configuration changes are performed.

Only the exact known Godot `get_filesystem_type` volume-query diagnostic is
classified `PassedWithDiagnostics` during editor import. Full stderr is retained;
other errors fail. Actual import produced two such diagnostics; consumption
stderr was empty. The volume query remains unverified.

This is real resource consumption, not a rendering, audio-quality, physical-input
or screen-reader test. No third-party addon code is loaded. Original fixture code
uses [the samples MIT license](../LICENSE); the media's [MIT license](../../starter-assets/assets/LICENSE)
and saved editor's own copyright notices remain separate.
