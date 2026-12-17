# PortableUpdateWatcher

Portable app detection, updater recovery and WPF first run.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/PortableUpdateWatcher)

## Developer lessons

- **First-run defects:** v1.3.5 fixed a WPF crash by explicitly binding read-only details one-way; v1.3.6 created the main window before welcome so closing welcome did not end the app. Put slow import scans off the UI thread and distinguish “version unknown” from not checked. Launch the extracted package in a fresh profile, close welcome, and check both the window and first scheduled scan.
- **Rollback review:** a separate source review found extraction failure and restore coverage needing proof. In an isolated app, force a late extraction failure with one replaced, one untouched and one newly added file. A restore has not succeeded unless old bytes are back, new files are gone and Data is intact. Use check-only mode if qualification is missing.
