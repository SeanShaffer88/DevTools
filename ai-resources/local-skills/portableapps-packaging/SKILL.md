---
name: portableapps-packaging
description: Package Windows 11 x64 applications in PortableApps.com format (appinfo.ini, Launcher INI, Installer INI) with strict file/registry portability.
---

# PortableApps.com x64 Packaging

## Contract
- Read `portableapps/AGENTS.md` and `portableapps/manifest.json` (or `portableapps/ai-bundle.md`) first.
- Target **Windows 11 x64** binaries (`App\<AppName>64` or `App\<AppName>` x64); do not bundle ARM64 binaries.

## Workflow
1. Follow the canonical PortableApps directory layout:
   - `App\AppInfo\appinfo.ini` (accurate `Format`, `Version`, `DisplayVersion`, `ExtractIcon`, `Start`, `License`).
   - `App\AppInfo\Launcher\<AppName>Portable.ini` (handle `[Environment]`, `[FilesMove]`, `[DirectoriesMove]`, `[RegistryKeys]` cleanly so zero state leaks to `%APPDATA%` or `HKCU`).
   - `App\DefaultData\` for clean initial user settings; `Data\` stays empty in the package template.
2. Verify zero leftover host traces:
   - Confirm every config/cache path written by the app is redirected or moved back to `Data\` on exit.
   - Confirm no absolute paths are hardcoded in `Data\` (use `[FileWriteN]` replacements when the app stores absolute paths).
3. Validate `appinfo.ini` and Launcher INI keys against `portableapps/` failure-mode checklists before running PortableApps.com Launcher Generator / Installer.
