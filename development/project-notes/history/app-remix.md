# App Remix

Abandoned Windows command-panel prototype.

[Project notes index](../README.md)

## Developer lessons

- Prototype work removed the former shared UI dependency and passed a build. Desktop permission was interrupted, so no complete live Windows control test was established. Do not reuse the abandoned UI code or act on a different foreground window.
- For unrelated control panels, bind operation to the explicitly selected target and test headless command routing before any authorized live input. This is a historical lesson, not an instruction to restart App Remix.
