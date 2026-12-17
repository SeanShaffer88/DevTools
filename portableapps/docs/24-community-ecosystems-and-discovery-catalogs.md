# 24 — Community Packaging Ecosystems and Portable-App Catalogs

This directory adds useful external leads beyond the official
PortableApps.com manuals. It separates **format authority**, **alternative
packagers**, **code examples**, and **app catalogs**. A listing that says
"portable" is not proof of PAF compatibility, safe behavior, source
availability, or redistribution permission.

Links and live status were checked on 2026-12-08. Sites and repository
activity can change; recheck before depending on them.

## Start with official PAF sources

| Resource | Use it for | Boundary |
|---|---|---|
| [PortableApps.com Development](https://portableapps.com/development) | Current official tools, format guidance, and developer entry points | Primary authority for PAF and PAL |
| [PortableApps.com App Directory](https://portableapps.com/apps) | Officially listed PAF packages and production examples | A package example may still use older patterns; compare its files with current docs |
| [PortableApps.com Forums](https://portableapps.com/forums/development/portable_app_development) | Development questions, test releases, and community support | Forum posts are not a substitute for the current format specification |
| [PortableApps GitHub organization](https://github.com/PortableApps) | Official source repositories, especially [AppConfigs](https://github.com/PortableApps/AppConfigs) and [Launcher](https://github.com/PortableApps/Launcher) | Reconcile source snapshots with live documentation; some bundled manual material is stale |
| [PortableApps.com on SourceForge](https://sourceforge.net/projects/portableapps/) | Project downloads and historical files | Not the canonical format manual; SourceForge returned HTTP 403 to this automated check, so inspect manually |

For a PAF package, begin with the local
[`01-format-spec.md`](01-format-spec.md),
[`02-installer-and-installer-ini.md`](02-installer-and-installer-ini.md),
and [`13-ecosystem-and-source-repositories.md`](13-ecosystem-and-source-repositories.md).

## Other Windows launchers, suites, and distribution systems

These projects can teach packaging patterns, but they are separate
implementations. Their launchers and installers do not become PAL or PAF by
being used for a Windows portable app.

| Resource | What it offers | How to use it here |
|---|---|---|
| [Portapps](https://portapps.io/) · [apps](https://portapps.io/apps/) · [configuration](https://portapps.io/doc/configuration/) · [GitHub organization](https://github.com/portapps) | A separate Windows portable-app collection and framework. Its [main repository](https://github.com/portapps/portapps) describes app-specific Go wrappers and portable setup/7-Zip outputs; the repository metadata reports MIT, with activity in December 2026 | Strong comparison for wrapper architecture and automation. Not PAF; check each app's source, license, and redistribution terms separately |
| [winPenPack](https://www.winpenpack.com/en/) · [downloads](https://www.winpenpack.com/en/download.php) · [SourceForge project](https://sourceforge.net/projects/winpenpack/) | An independent portable-software collection. The live downloads page listed current app updates and an X-Launcher 1.5.4 entry when checked | Useful launcher and collection reference. Its conventions and package outputs are not PAF; individual apps carry separate licenses |
| [Apache OpenOffice: X-ApacheOpenOffice from winPenPack](https://openoffice.apache.org/blog/x_apacheopenoffice_a_portable_applications.html) | An Apache OpenOffice blog post about a winPenPack portable edition, published in 2013 | Historical case study, not current packaging instructions |
| [NSIS at SourceForge](https://nsis.sourceforge.io/) · [NSIS GitHub mirror](https://github.com/NSIS-Dev/NSIS) | General Windows installer scripting; the GitHub repository identifies itself as a mirror of the SourceForge project | Useful when studying PAL's NSIS foundation or approved custom code. Do not replace the official PortableApps.com Installer with a generic NSIS build and call it a PAF installer. SourceForge returned HTTP 403 in this check |
| [AutoIt](https://www.autoitscript.com/site/autoit/) | Windows automation and scripting | General tooling only; not a PAF or PAL extension point |
| [AutoHotkey](https://www.autohotkey.com/) | Windows hotkey and automation scripting | General tooling only; not a PAF or PAL extension point |
| [LiberKey](https://www.liberkey.com/en.html) | A managed portable-app suite, catalog, and update service; the live site showed current application versions when checked | Separate suite and catalog, not a PAF development authority |
| [SyMenu](https://www.ugmfree.it/) | Independent portable launcher and app-catalog lead | Automated access returned HTTP 999; current details were not verified, so use as a lead only |
| [NirLauncher](https://launcher.nirsoft.net/) | NirSoft's launcher and catalog of its portable utilities | Useful as a vendor-specific suite example; not a general PAF packager |
| [Microsoft Sysinternals Suite](https://learn.microsoft.com/sysinternals/downloads/sysinternals-suite) | Microsoft's own collection of Windows troubleshooting utilities | Good reference for a publisher-supplied utility bundle, not a packaging-development source |
| [Zero Install](https://0install.net/) | An independent, open-source, cross-platform software distribution system with its own feeds and cache model | Compare its distribution model only; it does not implement PAF or PAL |
| [Portable Start Menu](https://www.aignes.com/psmenu.htm) | Independent tray/menu launcher; the publisher currently lists version 4.2 for Windows 10/11 64-bit | Launcher UX reference only; not a PAF package or packaging tool |
| [PStart](https://www.pegtop.net/start/) | Older tray launcher with relative-path support for removable drives | Version 2.11 is listed; treat as a legacy launcher example |

### Community repositories: examples, not specifications

| Repository | Checked status | Safe reading |
|---|---|---|
| [daemondevin/pac-man](https://github.com/daemondevin/pac-man) | Last pushed 2026-11-22; MIT metadata; README calls it pre-production and explicitly discourages production deployment | Watchlist for PAL-based compatibility and rollback ideas only. Its own README says configuration and behavior may change and some paths may leave host changes after a crash |
| [daemondevin/GitHubDesktopPortable](https://github.com/daemondevin/GitHubDesktopPortable) | Last pushed 2026-10-20; MIT metadata; README self-describes a PAF package and says it uses pac-man | A third-party example, not an official compliance result. It advertises x64 and ARM64; only x64 ideas fit this repo's target, and pac-man's pre-production warning applies |
| [salvadorbs/Asuite](https://github.com/salvadorbs/Asuite) | Last pushed 2026-11-23; GPL-3.0 metadata; open-source Windows launcher | Useful alternate-launcher architecture, not a PAF packager; follow GPL terms if adapting code |
| [3D1T0R/PortableApps.com-DevelopmentToolkit](https://github.com/3D1T0R/PortableApps.com-DevelopmentToolkit) | Community copy; last repository push was in 2016 | Historical toolkit lead only. Repository metadata did not identify a license; verify any code's license before reuse |
| [sheabunge/PortableApps](https://github.com/sheabunge/PortableApps) | Describes itself as development-test apps without their own repository; last push was in 2015 | Old test-package examples, not a maintained reference |
| [mrahs/portable-apps](https://github.com/mrahs/portable-apps) | GitHub marks it archived; last push was in 2020 | Explicitly historical launcher examples; repository metadata did not identify a license |
| [PoRTAPPzMOd](https://github.com/portappzmod/portappzmod.github.io) | README describes Windows wrappers using several implementation languages; last push was in 2019 | Independent wrapper examples only. Repository metadata did not identify a license; do not assume PAF conformance |
| [Faeq-F/Portable-Application-Launcher](https://github.com/Faeq-F/Portable-Application-Launcher) | Last push was in 2021; repository metadata did not identify a license | Basic Python/Tk launcher example only. Its README recommends antivirus exclusions; do not follow that advice or reuse code without verifying its license |

Before adapting any community code, inspect the repository's actual license,
source provenance, dependencies, and current state. A public repository is
not a blanket grant to redistribute the wrapped application's binaries.

## App discovery catalogs

Use these to find candidate software, then obtain the app from its publisher
and analyze it using [`07-end-to-end-workflow.md`](07-end-to-end-workflow.md).
Catalog descriptions and download links are leads, not security, license, or
portability guarantees.

| Catalog | Best use | Status / caveat |
|---|---|---|
| [PortableApps.com App Directory](https://portableapps.com/apps) | Find official PAF packages and compare their metadata and layouts | Official catalog; reconcile older package files with current guidance |
| [winPenPack downloads](https://www.winpenpack.com/en/download.php) | Find winPenPack packages, launcher files, tutorials, and libraries | Site was active and listed recent app updates when checked; separate ecosystem |
| [PendriveApps](https://pendriveapps.com/) | Editorial discovery of portable apps, utilities, and USB software | Its site describes a review process; still verify the publisher, license, and behavior yourself |
| [SnapFiles portable apps](https://www.snapfiles.com/features/portable-apps.html) | Browse a large reviewed software listing | Discovery only; not a PAF source |
| [Portable Freeware](https://www.portablefreeware.com/) | Find freeware described as portable and notes about behavior | Automated access returned HTTP 403, so current listings were not independently checked here |
| [Joo Seng's Portable Applications](https://joosengportableapp.blogspot.com/) | Third-party package listings and examples; the latest feed entry checked was dated 2026-12-04 and included a `.paf.exe` download labeled as an online installer | Discovery and inspection only, not an official PAF authority. Posts link to external file hosting; verify upstream source, publisher permission, hashes, license, and installer behavior yourself. No package compliance or safety review was performed |
| [Gizmo's Freeware portable list](https://www.techsupportalert.com/best-free-portable-programs.html) | Historical categorized recommendations | Page says last updated 2017; treat entries as dated leads |
| [SourceForge portable-app search](https://sourceforge.net/directory/?q=portable%20apps) | Search projects using portable-related descriptions | Broad, uncurated search results; project pages may block automated review |
| [Wikipedia portable-software list](https://en.wikipedia.org/wiki/List_of_portable_software) | Broad starting list for names to investigate | Community-maintained and unevenly sourced; never use as a package or safety authority |

## Excluded or downgraded links

| Link from the supplied directory | Why it is not a recommended current source |
|---|---|
| [ThumbApps.org](https://www.thumbapps.org/) | It now redirects to Imfule, an e-commerce social-media service, not the old portable-app site |
| [ThumbApps on SourceForge](https://sourceforge.net/projects/thumbapps/) | Historical project listing only; SourceForge returned HTTP 403 here, so current files and activity could not be checked |
| [Portable Flatpak experiment](https://github.com/burtvadr/Portable-Flatpak) | GitHub returned 404; it is also a Linux/Flatpak experiment, outside this Windows 11 x64 scope |
| [Google Chrome Portable Maker for Linux](https://github.com/shivamgoyal15/Google-Chrome-Portable-maker-for-linux) | Redirects to a Linux-specific `dpkg-deb` tool; repository activity is from 2020. Outside this Windows 11 x64 scope |
| [GitHub `portable-app` topic](https://github.com/topics/portable-app) and [`portable-software` topic](https://github.com/topics/portable-software) | Both topic URLs returned 404 in this check; use the organization/repository links above instead |
| [Portapps repositories link as supplied](https://github.com/storytold/craft-launcher/issues/33) | This opens an unrelated Craft Launcher feature request, not the Portapps organization; use [github.com/portapps](https://github.com/portapps) instead |
| [yaP — “yet another Portablizer” link as supplied](https://portableapps.com/node/41483) | The URL currently opens an Xfire Portable story, not a portablizer page; no matching tool was verified at that address |
| [Lupo PenSuite](https://www.lupopensuite.com/) | The homepage advertises the 2016 suite; treat as historical, not a current packaging tool |
| [WinInizio](https://www.wininizio.it/) | The supplied URL resolves to a general forum; it did not identify a current portable-app packaging project |
| [Geek.Menu](https://geekmenu.sourceforge.net/) | The supplied site returned HTTP 403; treat the Platform-fork reference as archival until its source and maintenance status are verified |

## Package spot-check: Subtitle Edit 5.4.0

The Jooseng post dated 2026-11-08 links its “Check latest version number”
text to the [Subtitle Edit upstream repository](https://github.com/SubtitleEdit/subtitleedit).
That repository reports an MIT license, and its
[v5.4.0 release](https://github.com/SubtitleEdit/subtitleedit/releases/tag/v5.4.0)
was published on 2026-11-06. The release offers a Windows x64 build; this
knowledge base considers only x64, not its ARM64 builds.

The blog post separately links a
[`SubtitleEditPortable` `.paf.exe`](https://joosengportableapp.blogspot.com/2026/11/subtitle-edit-540-multilingual.html)
hosted on Upload.ee. It labels the package “online installer rev26.06.24”
and tells users to enter version 5.4.0. The wrapper's source, license, hash,
signature, and payload were not reviewed. The upstream app's MIT license
does not establish rights or safety for that separate wrapper or any bundled
files. Do not mirror or reuse the blog package based on the app license alone;
start from the upstream x64 artifact and review the wrapper, dependencies,
and redistribution terms independently. No package was downloaded or run.

## Package spot-check: OpenShot Video Editor 4.1.1

The Jooseng post dated 2026-11-02 links its version-check text to the
[OpenShot upstream repository](https://github.com/OpenShot/openshot-qt). Its
`COPYING` file contains GNU GPL version 3. The related
[libopenshot](https://github.com/OpenShot/libopenshot) and
[libopenshot-audio](https://github.com/OpenShot/libopenshot-audio) projects
declare separate LGPL-3.0 and GPL-3.0 licenses, respectively; a redistributed
build needs a complete component and notice review.

The post lists version 4.1.1 and an online installer revision 26.04.08. The
upstream [v4.3.0 release](https://github.com/OpenShot/openshot-qt/releases/tag/v4.3.0)
was published on 2026-12-07 and includes a Windows x64 installer and checksum
files, so the post's listed version now trails upstream. Its separate
`.paf.exe` link is hosted on Upload.ee; no source for that wrapper, license,
hash, signature, or payload was reviewed. The upstream app's GPL does not
verify this wrapper or its bundled contents. Do not mirror or adopt the blog
package from the app license alone; use the upstream x64 release as the
starting point for an independent portability and compliance review. No
package was downloaded or run.

## Package spot-check: 7-Zip ZS 26.05-v1.5.7-R1

The Jooseng post dated 2026-11-04 links its version-check text to the
[7-Zip ZS upstream fork](https://github.com/mcmilk/7-Zip-zstd). Its
[published v26.05-v1.5.7-R1 release](https://github.com/mcmilk/7-Zip-zstd/releases/tag/v26.05-v1.5.7-R1)
matches the version listed in the post and includes Windows x64 assets. The
repository's current README also mentions a 26.06/v1.6.0 build, but the
published release list still identifies 26.05-v1.5.7-R1 as the latest
release; treat that newer README text as development information, not a
published package.

The upstream [`COPYING`](https://github.com/mcmilk/7-Zip-zstd/blob/master/COPYING)
states that most code is LGPL-2.1-or-later, with some code under the LGPL plus
an unRAR restriction and some under BSD-3-Clause. It requires binary
redistributions to reproduce related license information. The bundled codec
dependencies still need their own notice review.

The blog's separate `.paf.exe` is hosted on Upload.ee and labeled “online
installer rev26.11.04.” Its wrapper source, license, hash, signature, and
payload were not reviewed. The upstream license does not establish rights or
safety for that wrapper or its bundled contents. Do not reuse it based on the
upstream project's license alone. No package was downloaded or run.

## Package spot-check: MyPhoneExplorer 2.4

The publisher's [official page](https://www.fjsoft.at/en/) currently lists
version 2.4 and describes MyPhoneExplorer as freeware. The page checked did
not provide an open-source license or explicit rehosting permission; its
download link redirects to SourceForge, which returned HTTP 403 to this
automated check. Treat “freeware” as a download-cost label, not proof that a
third party may repackage or redistribute it.

Jooseng's 2026-11-28 post lists the same version and an
[`online installer rev25.10.29`](https://joosengportableapp.blogspot.com/2026/11/myphoneexplorer-24-multilingual.html)
hosted on Upload.ee. The wrapper source, terms, hash, signature, and payload
were not reviewed. The version match does not establish redistribution
permission or safety. No package was downloaded or run.

## Package spot-check: Slimjet 51.0.3.0

Jooseng's 2026-11-08 post lists Slimjet 51.0.3.0 and an
[`online installer rev26.11.04`](https://joosengportableapp.blogspot.com/2026/11/slimjet-51030-multilingual.html)
hosted on Upload.ee. The publisher's [download page](https://www.slimjet.com/en/dlpage.php)
currently lists stable 51.0.4.0 and an official 64-bit portable archive dated
2026-11-23, so the blog version trails the publisher.

Slimjet's own FAQ says it is free for personal and commercial use, and may be
redistributed only in its original form. That does not automatically authorize
the blog's separate PAF wrapper: its contents were not inspected, so whether
it preserves the browser unchanged is unknown. Prefer the publisher's own
x64 portable archive as the source for any independent portability review.
No package was downloaded or run.

## Selection rule

1. Use PortableApps.com documentation for PAF, PAL, Installer, and Platform
   behavior.
2. Use alternative packagers to compare implementation ideas, not to invent
   PAL keys or relax PAF validation.
3. Use catalogs only to discover candidates; download from the publisher and
   independently review provenance, license, hashes, privacy, and host
   changes.
4. Keep Linux and other non-Windows portability experiments outside this
   Windows 11 x64 knowledge scope.
