# Tools

Standalone utilities that speed up PortableApps.com package
development. None of them need Windows or the official tools.

| Tool | What it does |
|---|---|
| [`new-package.sh`](new-package.sh) / [`new-package.ps1`](new-package.ps1) | Scaffolds a new package from [`../templates/MinimalAppPortable/`](../templates/): copies the tree, renames the folder/files to `<App>Portable`, and substitutes the app name throughout the INI files and help page. |
| [`check-package.py`](check-package.py) | Static validator for package layout and documented `appinfo.ini`, Launcher INI, and `installer.ini` sections/keys. It checks literal `%PAL%` values, version shape, path containment, numbered entries, online-download hashes, and selected safety rules. It does not prove runtime portability, installer acceptance, or licensing. `--launcher-mode custom` skips PAL INI checks and does not certify custom launcher behavior. Python 3, standard library only. |
| [`paf-data.json`](paf-data.json) | Machine-readable documented section/key inventory and current official tool versions. Keep it synchronized with docs/01, docs/02, and docs/04. |
| [`package.gitignore`](package.gitignore) | `.gitignore` for a package source repo — keeps the generated `pac_installer_log.ini` and build outputs out (AGENTS.md rule). |
| [`build-ai-bundle.py`](build-ai-bundle.py) | Regenerates this PortableApps folder's `manifest.json` and `ai-bundle.md`. Run from `portableapps/` or pass that folder as the argument; do not run it against the monorepo root. |

`check-package.py` targets ordinary app packages; it does not validate
`plugininstaller.ini`. It is a static check, not a substitute for the
official Generator/Installer, Windows runtime tests, licensing review, or
either release checklist.

Usage examples are in each file's header. The validator's inventories
come from `docs/01`, `docs/02`, and `docs/04`; when those references
change, update `paf-data.json`, its tests in `../../tests/`, and
`check-package.py` together. Run the root test suite before merging.
