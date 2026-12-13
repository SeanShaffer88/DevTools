# VideoToFrames

Frame extraction, numbering, and crash-safe output folders.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/VideoToFrames)

## Developer lessons

- **Not a fixed-rate sampler:** choose the first actual video track and exclude cover art. Extract every displayed frame in order without inventing constant frame timing. Sequential file names are ordering, not presentation timestamps; query timestamps separately if needed.
- **Output contract:** stage partial extraction outside the final directory name, preserve the input and choose a new output folder on collision. Regress with a variable-frame-rate fixture, a video with cover art, corruption, a canceled process and a path containing spaces. Exercise the PowerShell JSON entry point and verify stdout contains only JSON.

## Windows GUI and package checks

- Count with the same stream selection and sample settings as extraction. If the user skips counting, show completed frames without a total. Keep progress on standard error so scripts still get only JSON on standard output. [GUI and count evidence](https://github.com/SeanShaffer88/VideoToFrames/blob/30fa43e8/DEVELOPER-NOTES.md#windows-gui-and-timestamped-sheets-pr-7).
- In a packaged test, pass the actual FFmpeg and ffprobe binaries as a matched pair. A copied package-manager shim can point back to its old installation path and fail after a move. Test the released predecessor, upgrade, extraction, and uninstall with unrelated files inside the install tree. The [1.3.0 Windows qualification](https://github.com/SeanShaffer88/VideoToFrames/blob/30fa43e8/DEVELOPER-NOTES.md#130-windows-package-qualification) used a disposable runner; it did not requalify the PortableApps wizard on a physical PC.
