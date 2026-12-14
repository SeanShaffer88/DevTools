# ytTrayDL

Optional local tools, worktree selection, and portable paths.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/ytTrayDL)

## Developer lessons

- v0.15.4 prevents an empty custom-tool path from being copied to the clipboard, and gives Copy and Clear distinct accessible names; v0.15.3 separates optional local tools from common queue work. Regress empty, custom and automatically resolved paths, including spaces/Unicode and keyboard focus.
- A previous branch synchronization needed the exact CLI checkout and correct upstream. Keep unrelated user changes and test a known permitted source or local fixture; don't include personal paths in screenshots or assert live provider support from README alone.

## 0.16.0 / 0.16.1 — calm redesign and safety labels (2026-12-13)

- Problem: dark text on a deeper red primary fill fails body contrast. Solution: cream text on a dark soft-red fill. The pair passes with a wide margin.
- Problem: global egui button padding and interact size changes break paged Settings layout tests. The Settings plan uses fixed row heights. Solution: keep the global values. Put calm spacing in local scopes only.
- Problem: a group card and a well frame in the main panel overflow the minimum window. Solution: use a compact card. Add the exact extra height to the editor reserve value. Test the minimum size in the same change.
- Trap: Windows-target clippy cannot run on the Linux VM. The ring build script needs the MSVC `lib.exe` tool. Use Windows CI for that gate.
- Trap: connector `push_files` fails for large local files in command arguments. Use the `github push-files` CLI with a NUL paths file.
- Safety: the CrimsonInstall uninstaller removes the whole install folder. The app now warns in Settings when the download folder is inside it, and the default folder fallback uses the temp folder, never a path next to the program.
- Trust model lives in the repo at `docs/SECURITY.md`: ffmpeg SHA-256 only, yt-dlp pinned OpenPGP.

## 0.16.2 — PAF portable and release publish fix (2026-12-13)

- PAF adoption: the release workflow now builds a real PortableApps `.paf.exe` package with the shared DevTools PAF tools. The `.paf.exe` replaces the portable zip. Release shape: Setup.exe, `.paf.exe`, real-media-evidence JSON, `SHA256SUMS.txt`. No zip ships.
- Publish fix: the release workflow now uploads the assets itself and verifies the hashes after upload. The old flow could leave a published release with no assets.
- Trap: an empty prior release blocks the upgrade test. The previous-stable upgrade job needs a prior release with real assets to install. A release with no assets gives the job no base build.
- Verified: the v0.16.2 release page lists all four assets in uploaded state. No portable zip is present.
## 0.16.3 — Download Now button (2026-12-13)
- Download Now reuses the Queue admission path (enqueue_manual_batch + pump). It adds no new download rule. The GUI only adds one intent flag.
- Trap: the main panel sits within ~1 px of its minimum-window budget. One extra button row overflows it. Fix: compact local spacing in the panel only (5 px vertical gaps, smaller well/card margins, slimmer status line, 32 px nav). Do not change global theme spacing; Settings layout tests depend on it.
- Trap: the gradient primary button paints its own text and sets no AccessKit label. Widget tests must click its rect, not its label.
