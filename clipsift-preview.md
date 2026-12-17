# ClipSift preview milestone - notes

Date: 2026-12-16.

## What was built

- WPF app on .NET 10. The app embeds an mpv process in a child window.
- The app talks to mpv over a named pipe. The app uses JSON commands.
- Core state lives in a separate project. The core has no window code. A small console program checks the core rules.

## Traps

- An MSVC mpv build can fail on a clean Windows machine. The build needs a runtime that the machine does not have. Use a tested MinGW build with no separate install.
- The GitHub connector cannot write files under .github/workflows. The write returns 403. Use the GitHub upload page for workflow files.
- Runner images do not promise a .NET 10 SDK. The workflow must install the SDK with setup-dotnet.
- A private repo does not clone with plain git on this VM. Read the files with the GitHub connector. Push the files with the connector snapshot route.

## Fixes

- The player starts with no user config, no scripts, and a file-only protocol list.
- The app checks the path before it opens a file. The app rejects links, network paths, and unsupported types. A bad replacement file keeps the current preview and markers.
