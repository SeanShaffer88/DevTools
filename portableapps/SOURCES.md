# Sources

The format and tool-reference documents summarize official PortableApps.com
documentation; their current tool versions were checked on **2026-12-08**.
Docs 21 and 22 are original field notes from real projects, not official
format claims. If this repo and an official page disagree, the official
page is correct and this repo should be fixed.

## Primary sources

| Topic | Official source |
|---|---|
| Development hub (tool versions) | https://portableapps.com/development |
| Format 3.9 specification (layout, appinfo.ini, installer.ini, icons, plugin installers, permissions) | https://portableapps.com/development/portableapps.com_format |
| Launcher manual (2.2) — index | https://portableapps.com/manuals/PortableApps.comLauncher/ |
| Launcher INI reference | https://portableapps.com/manuals/PortableApps.comLauncher/ref/launcher.ini/ (pages: launch, activate, livemode, environment, registry, filesystem, filewriten, language, qt, services) |
| Environment variable substitution | https://portableapps.com/manuals/PortableApps.comLauncher/ref/envsub.html |
| Language variable values | https://portableapps.com/manuals/PortableApps.comLauncher/topics/languages.html |
| INI file syntax | https://portableapps.com/manuals/PortableApps.comLauncher/ini.html |
| Custom code | https://portableapps.com/manuals/PortableApps.comLauncher/advanced/custom.html |
| PAL 2.1 changes (Custom.nsh / Debug.nsh locations) | https://portableapps.com/manuals/PortableApps.comLauncher/releases/2.1.html |
| Format spec as reproduced in the Launcher manual | https://portableapps.com/manuals/PortableApps.comLauncher/ref/paf/ (appinfo.html, installer.html) |
| Launcher app page (download) | https://portableapps.com/apps/development/portableapps.com_launcher |
| Installer app page (download) | https://portableapps.com/apps/development/portableapps.com_installer |
| Launcher source repository | https://github.com/PortableApps/Launcher |
| Portapps (independent Windows packaging framework) | https://portapps.io/ and https://github.com/portapps/portapps |
| winPenPack (independent portable collection and launchers) | https://www.winpenpack.com/en/download.php |
| Apache OpenOffice's winPenPack case study (2013) | https://openoffice.apache.org/blog/x_apacheopenoffice_a_portable_applications.html |
| NSIS GitHub mirror | https://github.com/NSIS-Dev/NSIS (mirror of the SourceForge project) |

## Local artifact checks

- The source-qualified PAL 2.2.9 archive at
  `development/acquisitions/payloads/portableapps-launcher/PortableApps.comLauncher_2.2.9.paf-DevTools-source-qualified.zip`
  was checked for `Custom.css`: no runtime hook or file was present; the
  archive's CSS files belong to its HTML manual. This is evidence about that
  Launcher release, not proof that no app-specific wrapper has ever used the
  same filename.
- The official Launcher manual documents compiled `Custom.nsh` segments and
  a separate end-user `<AppID>.ini`; it does not describe a PAF-level CSS
  extension. Treat any `Custom.css` behavior as app-specific until its
  consumer and location are verified.

## Community and archival sources

The original source set was mined on 2026-11-16; PortableAppZ and the
community resources in
[`docs/24-community-ecosystems-and-discovery-catalogs.md`](docs/24-community-ecosystems-and-discovery-catalogs.md)
were checked on 2026-12-08. Durable content is mirrored or distilled inside
this repo (see `docs/13-ecosystem-and-source-repositories.md` and
`docs/14-beginner-packaging-guide.md`), so readers do not need to visit
sources for the summarized techniques.

| Source | What was taken from it |
|---|---|
| https://github.com/PortableApps/AppConfigs | Production configs for every published app; Notepad++ and 7-Zip sets mirrored verbatim in `examples/real-world/` |
| https://github.com/PortableApps/Launcher | Launcher source + bundled manual source. ⚠️ Its `Other/Source/Manual/ref/paf/installer.rst` is an **outdated snapshot** (still shows `DownloadMD5`, `Extract1To`) — the live Format 3.9 page wins |
| http://hg.code.sf.net/p/portableapps/installer | The Installer's own source (Mercurial) — how `installer.ini` is interpreted |
| https://sourceforge.net/projects/portableapps/files/PortableApps.com%20Template/ | Official Application Template downloads (3.9.2) |
| https://github.com/uroesch/PortableAppsTemplate | Community cookiecutter template + PowerShell/Docker build pipeline (unofficial) |
| https://sourceforge.net/projects/paf-assistant/ | "PAF Assistant" — note the live project slug is `pafassistant` (https://sourceforge.net/projects/pafassistant/); unmaintained since 2015 |
| https://portableappz.blogspot.com/2009/05/tutorial-portable-with-nsis.html | PortableAppZ's 2009 custom-NSIS launcher tutorial; historical only, not current PAL/PAF authority |
| https://portableappz.blogspot.com/ | Independent portable-app and “Online” wrapper examples; not proof of PAF compliance, payload integrity, or redistribution permission |
| https://web.archive.org/web/20191011180434/https://portableapps.com/development/beginner_packaging | The beginner packaging guide (Wayback served the 2019-03-01 capture); distilled in `docs/14-beginner-packaging-guide.md` |
| http://web.archive.org/web/20191011180434/https://portableapps.com/development | Historical development hub — superseded by the live page for versions/downloads |
| https://portableapps.com/comment/5280#comment-5280 | "A basic NSIS tutorial" — the pre-PAL hand-written launcher skeleton |
| https://portableapps.com/node/21546 | Forum thread: why a ZIP/tarball cannot be compiled into a `.paf.exe` directly (must be in Format first) |
| https://portableapps.com/forums/development/portable_app_development | Portable App Development forum — process and community practice |
| https://github.com/daemondevin/pac-man | Independent PAL-based framework; its README marks the project pre-production, so treat it as a design lead only |
| https://github.com/daemondevin/GitHubDesktopPortable | Third-party self-described PAF package; depends on pre-production pac-man and advertises x64/ARM64 |
| https://github.com/salvadorbs/Asuite | Independent GPL-3.0 Windows launcher; not a PAF packaging tool |
| https://github.com/Faeq-F/Portable-Application-Launcher | Old basic launcher; no repository license metadata found, and its README's antivirus-exclusion advice is not endorsed |
| https://0install.net/ | Independent feed/cache-based distribution system; not PAF or PAL |
| https://github.com/portapps | Correct Portapps organization link; the supplied link pointed to an unrelated Craft Launcher issue |
| https://joosengportableapp.blogspot.com/ | Third-party package catalog; recent entries use `.paf.exe` links and some are marked online installers. Discovery only; no package compliance or safety review |
| https://github.com/SubtitleEdit/subtitleedit | Upstream Subtitle Edit source; GitHub reports MIT license |
| https://github.com/SubtitleEdit/subtitleedit/releases/tag/v5.4.0 | Upstream v5.4.0 release, published 2026-11-06; Windows x64 artifact listed |
| https://joosengportableapp.blogspot.com/2026/11/subtitle-edit-540-multilingual.html | Third-party `.paf.exe` spot-check; wrapper is separately hosted and was not downloaded or reviewed |
| https://github.com/OpenShot/openshot-qt | Upstream OpenShot source; `COPYING` contains GNU GPL version 3 |
| https://github.com/OpenShot/openshot-qt/releases/tag/v4.3.0 | Upstream v4.3.0 release, published 2026-12-07; Windows x64 installer and checksum files listed |
| https://github.com/OpenShot/libopenshot and https://github.com/OpenShot/libopenshot-audio | Related OpenShot components with distinct LGPL-3.0 and GPL-3.0 licenses |
| https://joosengportableapp.blogspot.com/2026/11/openshot-video-editor-410-multilingual.html | Third-party version 4.1.1 `.paf.exe` spot-check; wrapper was not downloaded or reviewed |
| https://github.com/mcmilk/7-Zip-zstd | Upstream 7-Zip ZS fork; repository has mixed licensing summarized in `COPYING` |
| https://github.com/mcmilk/7-Zip-zstd/releases/tag/v26.05-v1.5.7-R1 | Published release matching the Jooseng listing; Windows x64 assets available |
| https://github.com/mcmilk/7-Zip-zstd/blob/master/COPYING | Upstream license and binary redistribution notice requirements |
| https://joosengportableapp.blogspot.com/2026/11/7-zip-zs-2605-v157-release-1.html | Third-party `.paf.exe` spot-check; wrapper was not downloaded or reviewed |
| https://www.fjsoft.at/en/ | MyPhoneExplorer publisher page; lists version 2.4 as freeware, but no rehosting permission was established |
| https://joosengportableapp.blogspot.com/2026/11/myphoneexplorer-24-multilingual.html | Third-party version 2.4 `.paf.exe` spot-check; wrapper was not downloaded or reviewed |
| https://www.slimjet.com/en/dlpage.php and https://www.slimjet.com/en/faq.php | Publisher lists current 64-bit portable version and freeware redistribution terms (original form only) |
| https://joosengportableapp.blogspot.com/2026/11/slimjet-51030-multilingual.html | Third-party version 51.0.3.0 `.paf.exe` spot-check; wrapper was not downloaded or reviewed |

## Versions verified

- Format 3.9 (2026-03-02)
- Launcher 2.2.9 (2024-05-25); manual version 2.2
- Installer 3.9.26 (2026-12-03)
- Application Template 3.9.2 (2026-07-11)

## Prior project knowledge

Terminology and workflow conventions (RegShot-based analysis, clean-VM
testing, Development Test process) follow the long-standing PortableApps.com
community practice as documented on portableapps.com forums and the
development pages above.
