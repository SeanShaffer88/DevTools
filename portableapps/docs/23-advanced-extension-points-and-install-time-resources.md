# 23 — Advanced Extension Points, Sidecars, and Install-Time Resources

This guide separates **PortableApps.com Format (PAF)** features from
application-specific files and custom code. It maps the documented extension
surfaces and shows how an installer can fetch related resources during install.
For exact keys, the detailed references linked below remain authoritative.

## First: identify which layer owns the file

Several different files can share an app's name. Their directory and consumer
matter more than the filename.

| File/location | Owner and purpose | What reads it |
|---|---|---|
| Package-root `<AppID>.ini`, beside `<AppID>.exe` | End-user launcher preferences such as `DisableSplashScreen`, `RunLocally`, and `AdditionalParameters` | PAL; custom keys require matching `Custom.nsh` code |
| `App\AppInfo\Launcher\<AppID>.ini` | Build-time PAL configuration: launch target, redirection, environment, registry, file moves, and other launcher behavior | Launcher Generator; the settings are compiled into the generated launcher |
| `App\AppInfo\Launcher\Custom.nsh` | PAL custom NSIS segments and hooks | Launcher Generator; regenerate the launcher after edits |
| `App\AppInfo\installer.ini` | Install-time behavior, including online downloads, optional content, upgrade rules, and local-file import | PortableApps.com Installer |
| `Other\Source\PortableApps.comInstallerCustom.nsh` | Installer custom-code hooks | PortableApps.com Installer |
| `Custom.css` | **Not a documented PAF, PAL, or Installer configuration file** | Only the specific app, web UI, or custom wrapper that explicitly loads it |

`<AppID>.ini` beside the launcher and
`App\AppInfo\Launcher\<AppID>.ini` are different files. PAL's documented
user-config keys and custom launcher behavior are in
[`04-launcher-ini-reference.md`](04-launcher-ini-reference.md) and
[`05-launcher-advanced-custom-code.md`](05-launcher-advanced-custom-code.md).

### What `Custom.css` means

The filename alone does not identify a PortableApps integration. The PAL
2.2.9 package archive contains CSS for its HTML manual, but no runtime
`Custom.css` loader or PAF sidecar convention. PAL's documented compiled
extension point is `Custom.nsh`, not CSS. See the official
[Launcher manual](https://portableapps.com/manuals/PortableApps.comLauncher/)
and [Launcher source repository](https://github.com/PortableApps/Launcher).

You may have seen a real app or wrapper using a file named `Custom.css`; that
would be an **app-specific contract**, not something the Platform, PAF
Installer, or PAL automatically consumes. To package one safely:

1. Find the executable, web view, or wrapper that opens the file and confirm
   the exact expected path, filename, encoding, and reload behavior.
2. Put it where that consumer expects it. Prefer the app's folder under
   `App\` for shipped, replaceable assets. Put a user-editable override in
   `Data\` only if the app supports reading it there or PAL can safely
   redirect it.
3. Do not put it beside the package launcher merely because it is beside
   `<AppID>.ini` in an example. The package root is not a general app-asset
   directory; test any required root-level file with the official Installer
   and Platform.
4. Verify that the stylesheet is actually loaded, survives a clean install
   and upgrade as intended, and does not contain machine-specific paths or
   sensitive data.

If the exact package or wrapper is unknown, keep its CSS behavior marked
**unverified**. Do not add `Custom.css` to PAL's INI schema or validator as
though it were a standard feature.

### Historical custom-launcher techniques

The independent [PortableAppZ NSIS tutorial (2009)](https://portableappz.blogspot.com/2009/05/tutorial-portable-with-nsis.html)
shows a custom launcher with its own `*Portable.ini`, argument forwarding,
portable/local settings save-and-restore, and a custom BMP splash. That helps
explain why older portable packages may have sidecar files beside their
launcher. It does **not** establish a `Custom.css` convention or current PAL
support.

Its `AllowMultipleInstances`, `CheckRegWrite`, and `SplashScreenName` keys
belong to that legacy implementation; do not paste them into a PAL
configuration. Compare behavior with current PAL keys and hooks in
[`04-launcher-ini-reference.md`](04-launcher-ini-reference.md) and
[`05-launcher-advanced-custom-code.md`](05-launcher-advanced-custom-code.md).
The tutorial also recommends disabling UAC or running as administrator;
that advice is outdated and should not be followed. Use least privilege
([`18-security-privacy-and-abuse.md`](18-security-privacy-and-abuse.md)).

## Documented extension-point map

| Need | Supported mechanism | Reference |
|---|---|---|
| Describe the package, icon set, dependencies, file types, protocols, taskbar identity, or menu entries | `App\AppInfo\appinfo.ini` metadata | [`01-format-spec.md`](01-format-spec.md) |
| Choose the executable, pass arguments, select 32/64-bit binaries, set environment variables, manage files/directories/registry, rewrite paths, or configure language, Java, Qt cleanup, Live mode, and process waiting | PAL Launcher INI; only documented sections and keys | [`03-launcher-overview.md`](03-launcher-overview.md), [`04-launcher-ini-reference.md`](04-launcher-ini-reference.md), [`06-environment-variables.md`](06-environment-variables.md) |
| Add behavior the PAL INI cannot express | `Custom.nsh` lifecycle hooks and NSIS code; compile-time, not a runtime script | [`05-launcher-advanced-custom-code.md`](05-launcher-advanced-custom-code.md) |
| Diagnose launcher behavior | `Debug.nsh`, Generator output, controlled tracing, and a clean test machine | [`08-testing-debugging-troubleshooting.md`](08-testing-debugging-troubleshooting.md) |
| Download or extract application files/resources at install time | `installer.ini` `[DownloadFiles]`, with a pinned hash and a supported destination/extraction method | [`02-installer-and-installer-ini.md`](02-installer-and-installer-ini.md), this guide below |
| Offer language or architecture choices | Installer `[OptionalComponents]`, with explicit optional file/directory lists | [`02-installer-and-installer-ini.md`](02-installer-and-installer-ini.md) |
| Preserve/remove selected content on upgrade, import a local installation, or create a legacy copy | Installer sections such as `[FilesToPreserve]`, `[CopyLocalFiles]`, and `[LegacyVersions]` | [`02-installer-and-installer-ini.md`](02-installer-and-installer-ini.md), [`16-updating-a-package.md`](16-updating-a-package.md) |
| Add a separately installable extension or shared component | `plugininstaller.ini`; `PluginType=CommonFiles` is reserved for designated shared components | [`02-installer-and-installer-ini.md`](02-installer-and-installer-ini.md), [`10-platform-integration.md`](10-platform-integration.md) |
| Integrate with the PortableApps.com Platform | `appinfo.ini` metadata for discovery, updates, dependencies, file/protocol associations, cached downloads, and taskbar pinning | [`10-platform-integration.md`](10-platform-integration.md) |
| Include an app-specific plugin, stylesheet, or other sidecar | Follow the app's own documented path and lifecycle; PAF does not define arbitrary sidecar names | [`07-end-to-end-workflow.md`](07-end-to-end-workflow.md), [`15-users-contexts-and-environments.md`](15-users-contexts-and-environments.md) |
| Use a non-PAL launcher | A documented, package-specific exception; validate the package structure separately and test that custom launcher end to end | [`22-appwrap-portable-launcher-lessons.md`](22-appwrap-portable-launcher-lessons.md) |

Prefer the highest-level documented feature that works: app-native portable
settings, then PAL INI, then PAL custom code. Use Installer custom code only
when the documented installer settings cannot express the requirement.
Custom code is executable code and must be reviewed, licensed, tested, and
rebuilt with the official tool. Do not invent INI keys or assume a feature
exists because an unrelated package has a similarly named file.

## Downloading resources while installing a PAF

This is a PortableApps.com **Installer** feature, configured at
`App\AppInfo\installer.ini`. It runs while the `.paf.exe` installs; it is not a
PAL launcher download, an app self-updater, or a promise that the Platform will
cache the file. The online installer can fetch the base application **and
related resources** such as a language pack or runtime asset archive, when the
publisher permits this packaging and the installed layout is correct.

### Supported payload operations

The documented `[DownloadFiles]` family supports:

- `DownloadURL` and one separate `Download2URL` payload, with their own
  display names, filenames, SHA-256 hashes, install-size values, and
  extraction/copy settings.
- `DownloadKnockURL` before a download when a publisher requires a page visit
  to establish a cookie or token; there is also a `Download2KnockURL`.
- `DownloadTo` / `Download2To` to copy a downloaded file into the package.
- `DownloadInnoExtractTo` and `DownloadInnoExtractFrom` for Inno Setup
  installers.
- `AdvancedExtract#To` / `AdvancedExtract#Filter` and their `Download2`
  equivalents for supported 7-Zip-style extraction; `DoubleExtract*` handles
  a nested archive.
- `DownloadCachedByPAc` / `Download2CachedByPAc` to mark a payload for the
  PortableApps.com Platform's download cache. The standalone installer does
  not use that cache.

Use the actual key spelling from [`02-installer-and-installer-ini.md`](02-installer-and-installer-ini.md).
The second resource is a second payload, **not** a mirror or fallback for the
first. This repo's documented schema has `Download2*`; do not invent
`Download3*`. For more resources, prefer one publisher archive containing
the needed files, or include redistributable assets in the package. Any
custom network downloader needs a separate source, security, licensing, and
runtime review; it is not made portable merely by putting it in installer
custom code.

### Example: application archive plus a resource archive

The URLs and hashes below are placeholders. Replace them with publisher
URLs and independently verified 64-character SHA-256 values before building.
Do not publish an installer with the placeholder values.

```ini
[DownloadFiles]
DownloadURL=https://downloads.example.invalid/App.zip
DownloadName=App files
DownloadFilename=App.zip
DownloadSHA256=REPLACE_WITH_REAL_64_CHARACTER_SHA256
AdditionalInstallSize=42000
AdvancedExtract1To=App\AppName
AdvancedExtract1Filter=**

Download2URL=https://downloads.example.invalid/App-Language-Resources.zip
Download2Name=Language resources
Download2Filename=App-Language-Resources.zip
Download2SHA256=REPLACE_WITH_REAL_64_CHARACTER_SHA256
Download2AdditionalInstallSize=2400
Download2AdvancedExtract1To=App\AppName\Languages
Download2AdvancedExtract1Filter=**
```

If the downloaded resources belong under another app-specific folder, change
the destination to that path. `AdvancedExtract1Filter=**` extracts the whole
archive recursively; narrow the filter when the publisher archive contains
wrappers, unrelated files, or an installer executable that must not ship.
The launcher starts only after installation, so its PAL INI usually needs no
special handling for how these files arrived.

For a single downloaded file that should be copied rather than extracted, use
the documented `DownloadTo` form. For Inno Setup installers, use
`DownloadInnoExtractTo` and, where needed, `DownloadInnoExtractFrom`. Do not
combine `DownloadTo` with extraction keys for the same payload.

### Hashing and release checks

On Windows, calculate a downloaded file's hash with PowerShell:

```powershell
(Get-FileHash .\App.zip -Algorithm SHA256).Hash
```

Verify the file came from the intended publisher before recording its hash.
HTTPS protects the transport; the pinned hash detects changed or substituted
content. A matching hash alone does not prove that the payload is trustworthy.
If the publisher changes a file at the same URL, deliberately verify the new
file and update the hash; never remove the hash to make installation proceed.

Before release, use the current official Installer on Windows 11 x64 and test
at least:

- A fresh online install with both network payloads present; confirm each
  lands at the intended path and the launcher uses the resource.
- A fresh install after changing one byte in a test payload; confirm the
  hash failure is handled safely.
- A clean upgrade with existing `Data`; confirm resources update as intended
  and user state remains intact.
- The Platform-cached route if either `DownloadCachedByPAc` key is set.
- Network interruption and retry behavior. The Installer's handling of
  interrupted downloads is not established by this repository's local
  evidence; record the actual result for the release.
- Optional-component interactions if the downloaded resources are meant to
  be optional. Do not assume `Download2*` is conditionally downloaded just
  because `[OptionalComponents]` exists.

The existing
[`06-online-installer-app.md`](../examples/06-online-installer-app.md)
demonstrates one downloaded application payload. This guide extends it to a
second resource payload; neither example replaces a clean install and upgrade
test with the current official Installer.

The independent
[PortableAppZ blog](https://portableappz.blogspot.com/) also lists small
“Online” wrappers. Treat those as examples of a different implementation,
not as PAF Installer behavior, a source of verified hashes, or proof of
redistribution permission.
