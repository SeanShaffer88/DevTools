# Tools

Standalone utilities that speed up PortableApps.com package
development. The checkers need no Windows and no official tools;
`build-paf.ps1` drives the official Windows tools.

| Tool | What it does |
|---|---|
| [`new-package.sh`](new-package.sh) / [`new-package.ps1`](new-package.ps1) | Scaffolds a new package from [`../templates/MinimalAppPortable/`](../templates/): copies the tree, renames the folder/files to `<App>Portable`, and substitutes the app name throughout the INI files and help page. |
| [`check-package.py`](check-package.py) | **The shared preflight — one validator for every project.** Tree check: layout, `appinfo.ini` rules (Format 3.9, 4-part PackageVersion, the 10 categories, 512-char description, no double quotes), launcher INI naming and section names (unknown sections fail **silently** in PAL — this catches them), installer.ini sections and the Data-keep rule. `--release` mode fails on the gaps that hang or break builds (missing `help.html`, `appicon.ico`, `appicon_16.png`/`appicon_32.png`), on pins that differ from [`tools-manifest.json`](tools-manifest.json), and on language-suffixed output names (`--check-output`, with `--rename-output` to fix them). `--no-launcher` is the launcher-less shape: `[Control] Start` names the payload exe directly and there is no `App\AppInfo\Launcher` directory. `--check-built` / `--check-extracted` run the read-back check on a built `.paf.exe`: it extracts, the compiled `$PLUGINSDIR\modern-wizard.bmp` must hash-match the source banner, the PE icon must match `appicon.ico`, and `Data` must be kept. Python 3, standard library only; the read-back extraction uses 7-Zip. |
| [`build-paf.ps1`](build-paf.ps1) | **The shared build — one script for every project.** Per-project config only: package folder, installer folder, banner, icon. Checks the installer tool against the manifest pin, runs the preflight in release mode, generates the launcher (never expects a committed one), brands a temp copy of the installer in the builder slot with hash checks, builds with a time cap, normalizes the output name, and runs the read-back check. `-NoLauncher` passes the launcher-less shape through to the preflight. Windows + the official tools required; fetch it from a pinned DevTools commit. |
| [`tools-manifest.json`](tools-manifest.json) | The pinned-tool record: the current PortableApps.com Installer version + package SHA-256 and Launcher Generator version that every project pins and the preflight checks against. One update here moves every project. |
| [`paf-data.json`](paf-data.json) | The Format data the validator uses, in machine-readable form: current tool versions, the 10 categories, launcher/installer section inventories, `[Launch]`/`[Activate]` keys (including numbered `WaitForEXE#` entries), and the `%PAL:%` environment variables. |
| [`package.gitignore`](package.gitignore) | `.gitignore` for a package source repo — keeps the generated `pac_installer_log.ini` and build outputs out (AGENTS.md rule). |
| [`build-ai-bundle.py`](build-ai-bundle.py) | Regenerates the repo-root `manifest.json` (machine-readable file map + reading order) and `ai-bundle.md` (the whole knowledge base as one file) so AI tools that download the repo — ChatGPT included — can ingest it locally. Run after any content change. |

Use `check-package.py --launcher-mode custom` for a publisher-specific custom
launcher. It validates metadata and package layout, skips PAL INI checks, and
does not certify the custom launcher. Use `--no-launcher` instead when
`[Control] Start` names the payload executable and there is no PAL launcher.

Usage examples are in each file's header. The validator's inventories
come from `docs/01`, `docs/02`, `docs/04`, and `AGENTS.md` of this
repo; when the Format's documentation changes, update
`paf-data.json` and `check-package.py` together.
