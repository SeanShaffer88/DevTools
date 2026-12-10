# VideoToFrames

Frame extraction, numbering, and crash-safe output folders.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/VideoToFrames)

## Developer lessons

- **Not a fixed-rate sampler:** choose the first actual video track and exclude cover art. Extract every displayed frame in order without inventing constant frame timing. Sequential file names are ordering, not presentation timestamps; query timestamps separately if needed.
- **Output contract:** stage partial extraction outside the final directory name, preserve the input and choose a new output folder on collision. Regress with a variable-frame-rate fixture, a video with cover art, corruption, a canceled process and a path containing spaces. Exercise the PowerShell JSON entry point and verify stdout contains only JSON.
