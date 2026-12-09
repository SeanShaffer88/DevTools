# 23 — External Lessons and Resource Directory

Lessons from the wider portable-apps world, plus the resource
directory SEAN supplied on 2026-12-08. Doc 13 covers the official
ecosystem: AppConfigs, the Launcher and Installer source repos,
the templates, and the forums. This doc does not repeat doc 13.
It covers what doc 13 lacks: the checks and habits that stop
problems before they reach a package, and the catalogs and
third-party projects outside the official tree.

Each lesson names its source. A lesson with no live source check
is marked **Unverified**.

## Part A — Lessons

### Versions and sources of truth

1. **Check the development page for current tool versions
   before each build.** The page lists the Format 3.9
   specification (2026-03-02), Launcher 2.2.9 (2024-05-25),
   Application Template 3.9.2 (2026-07-11), and Installer
   3.9.18 (2026-07-20). A pinned installer goes stale in
   silence. Rule 7 of `../AGENTS.md` bars a release built
   with an installer superseded by more than 30 days.
   Source: https://portableapps.com/development (read
   2026-12-08).
2. **Do not treat the GitHub Installer repo as current.**
   The `PortableApps/Installer` repo on GitHub last changed
   on 2021-07-19. The real installer source is the Mercurial
   repo on SourceForge (doc 13). The `PortableApps/Launcher`
   repo last changed on 2024-04-16, and its bundled manual
   is an old snapshot (doc 13). Trust the live specification
   and the development page over repo snapshots.
   Source: https://github.com/PortableApps (read 2026-12-08).
3. **AppConfigs stays current; use it first.** The
   `PortableApps/AppConfigs` repo changed on 2026-03-23.
   It holds the production `appinfo.ini`, `installer.ini`,
   launcher INI, and custom code for the official apps.
   Find an app with the same trait as yours and read its
   config before you write your own (doc 13).
   Source: https://github.com/PortableApps (read 2026-12-08).
4. **Build `installer.ini` from scratch.** The manual prints
   a full example `installer.ini`. The manual says the
   example shows the options only. Do not copy it into a
   project. Add only the sections your package needs.
   Source: PortableApps.com Launcher manual, installer
   chapter (read 2026-12-08).
5. **Old manual pages name dead keys.** The manual snapshot
   still shows `DownloadMD5` and the `Extract1To` /
   `Extract1File` keys. The current format removed them.
   Use `DownloadSHA256`. A hash proves the file is the file
   you chose; it does not prove the file is safe (doc 18).
   Source: doc 13 source-conflict warning; manual installer
   chapter (read 2026-12-08).

### Launcher behaviour

6. **User edits belong in the user INI, not in the package
   config.** A user changed `ProgramExecutable` and
   `WaitForEXE2` in a package launcher INI and then asked
   if an update would erase the change. It would: upgrades
   replace `App\`. Put user overrides in the INI next to
   the launcher `.exe` (for example `GitPortable.ini`).
   Tell users this in `help.html`.
   Source: https://github.com/sheabunge/GitPortable/issues/46
   (read 2026-12-08).
7. **A shortcut that skips the launcher breaks the package.**
   In the same report, a user ran the app `.exe` directly
   to avoid the launcher window. The app then used the
   host home folder, not the portable one. Document one
   entry point only: the launcher.
   Source: https://github.com/sheabunge/GitPortable/issues/46
   (read 2026-12-08).
8. **Test registry restore against a real local install.**
   A forum report shows the launcher restore path can drop
   values: a `.reg` file shrank from 7 KB to 1 KB and kept
   only the last value. Test with a local copy installed.
   Check the host keys after exit. The host must end in
   its exact pre-run state (doc 01).
   Source: https://portableapps.com/node/63000
   (read 2026-12-08).
9. **Test that settings survive two runs.** A forum report
   shows an app that starts well but falls back to default
   settings on the next run. The cause was wrong
   `[FilesMove]` targets for the app's `%APPDATA%` files.
   A first launch proves nothing. Run, change a setting,
   exit, run again, and check the setting.
   Source: https://portableapps.com/comment/160545
   (read 2026-12-08).

### Know the base app before you package it

10. **Use The Portable Freeware Collection as a pre-check.**
    Each entry lists four fields: "Writes settings to",
    "Stealth", "Path portability", and "How to extract".
    Read the entry for your base app before you write any
    config. A "Stealth: No" entry names the leak you must
    fix or accept.
    Source: https://www.portablefreeware.com entries
    (read 2026-12-08).
11. **Some data is machine-bound by design.** Chrome
    Portable cannot move certificates and passwords: the
    browser ties them to the PC through the Windows
    certificate manager and per-PC locked settings. No
    launcher fixes this. Exclude such data, or state the
    limit in `help.html`. Do not promise full portability.
    Source: Portable Freeware entry for Google Chrome
    Portable (read 2026-12-08).
12. **Scan config files for stored absolute paths.** OBS
    Studio keeps absolute paths to media files in its scene
    collection. Those files are not portable even in
    portable mode. Grep the app's config files for drive
    letters and user paths. Fix hits with `[FileWriteN]`
    path migration (docs 04 and 20).
    Source: Portable Freeware entry for OBS Studio
    (read 2026-12-08).
13. **Control the base app's own updater.** Free Download
    Manager prompts for an upgrade at startup. The upgrade
    is a non-portable build. An in-app updater can replace
    your package with a normal install. Disable the
    updater, block its prompt, or warn the user in
    `help.html`.
    Source: Portable Freeware entry for Free Download
    Manager (read 2026-12-08).

### Other models, and what they teach

14. **Portapps proves a second model: unmodified app plus
    one wrapper.** Each Portapps package ships the upstream
    app unchanged. A small Go wrapper redirects data into
    the package folder. Its build downloads the upstream
    file, extracts it, compiles the wrapper, and writes
    SHA-256 checksums for every release file. Copy the
    habits — unmodified upstream, one wrapper, checksums
    for all files. Do not copy the layout: Portapps format
    is not PAF, and its names and folders do not belong in
    a `.paf.exe` package.
    Source: https://portapps.io/doc/contribute/ and the
    `portapps/portapps` repo summary (read 2026-12-08).
    The core repo is active: release v3.19.0, 2026-08-30.
15. **Apply the winPenPack test for the word "portable".**
    winPenPack defines a portable program with four rules.
    The program saves settings in its own folder. It writes
    nothing to user folders. It writes nothing to the
    registry. It runs from a USB drive and normalizes its
    paths when the drive letter changes. If an app fails
    one rule, it is not portable yet; it is a packaging job.
    Source: winPenPack project interview, SourceForge blog
    (read 2026-12-08).
16. **A launcher-only release is a lawful fallback.**
    winPenPack ships the X-Launcher alone for freeware.
    The user adds the program from the author's own site.
    The team got written permission from each author first.
    Use this shape when you may portabilize an app but may
    not redistribute it. The licence gate in doc 09 still
    applies in full.
    Source: winPenPack news and licence pages
    (read 2026-12-08).
17. **Keep user data apart from program files at update
    time.** winPenPack keeps X-Software settings in a
    `User\<Program>` folder, away from the program folder.
    An update overwrites the program folder and keeps the
    settings. PAF has the same rule with `Data\` (doc 01).
    Two projects reached the same rule by the same failure:
    an update that eats user settings.
    Source: https://www.winpenpack.com/en/page.php?26
    (read 2026-12-08).

### The added sources (SEAN, 2026-12-08, second list)

21. **Plan for the dirty exit, not only the clean exit.**
    pac-man, a PortableApps Compiler fork of PAL, keeps a
    journal. It records each change it makes to Windows
    before it makes the change. It undoes the changes when
    the app closes. If the app crashes, the power fails,
    or the user pulls the USB drive, the next launch undoes
    the last session first. Stock PAL backup and restore
    assumes a clean exit. Test the crash case: kill the
    app mid-run, then check the host and the next launch.
    Source: `daemondevin/DiscordPortable` README, built
    with pac-man (read 2026-12-08).
22. **A forked compiler changes the build contract.**
    pac-man renames the config files
    (`CompilerWrapper.ini`, `CompilerInstaller.ini`) and
    uses its own `%PAC:*` variables. Its packages state
    the rule in plain words: "To recompile this PAF you
    must use my PortableApps Compiler." A package built
    for a fork does not rebuild with the stock tools.
    Record the exact compiler and version in the package
    notes. Do not mix fork keys into a stock PAL package.
    Source: https://github.com/daemondevin/pac-man and
    https://github.com/daemondevin/GitHubDesktopPortable
    (read 2026-12-08).
23. **Fork features can cross format lines.** pac-man
    adds services, scheduled tasks, firewall rules, and
    registry redirection to the launcher. PAF rules bar
    services in PAL 2.2 and bar routing around that limit
    in custom code (`../AGENTS.md`). A feature that exists
    is not a feature you may ship. Check each fork feature
    against docs 01 and 18 before you use it.
    Source: pac-man README and wiki (read 2026-12-08).
24. **Even a compiler author ships metadata typos.**
    pac-man's own `appinfo.ini` once carried
    `AppID=PortableAppsComiler` and `[Format] Version=3.5`.
    A later commit fixed both. Lint `appinfo.ini` on every
    build: AppID spelling, Format version, four-part
    `PackageVersion` (doc 01, `../AGENTS.md` rule 3).
    Source: pac-man commit history (read 2026-12-08).
25. **A menu launcher is not a portablizer.** ASuite is an
    open-source portable launcher in the menu sense: it
    lists and starts apps from the tray. It does not
    redirect an app's writes. SyMenu, LiberKey, PStart,
    and the PortableApps Platform play the same role.
    Keep the two jobs apart in your head and in your docs:
    menus start apps; portablizers (PAL, X-Launcher, yaP)
    move settings. An app in a portable menu can still
    write all over the host.
    Source: https://github.com/salvadorbs/Asuite
    (read 2026-12-08).
26. **A clone that skips submodules does not build.**
    ASuite keeps its libraries in Git submodules. Its
    build needs a recursive clone, a package install
    script, and pinned tools (Free Pascal 3.2.2, Lazarus
    3.6). Its repo carries `BUILD.md` and
    `CONTRIBUTING.md`, and work runs on a `develop`
    branch; only releases reach `master`. When you take
    a dependency on any repo, read its build file first
    and record the extra steps. A green build on the
    author's machine proves nothing about a plain clone.
    Source: https://github.com/salvadorbs/Asuite and its
    build docs (read 2026-12-08).
27. **A project home can die; the repo survives.** The
    Portable Freeware entry for ASuite notes that the
    ASuite website is offline and points to the GitHub
    repo for the current release. Mirror the documents
    you depend on. This library exists for that reason.
    Source: Portable Freeware launcher list
    (read 2026-12-08).
28. **A list-based portablizer is only as good as its
    list.** yaP is a ready-built DIY launcher. Its INI
    lists the folders, files, and registry keys to move
    in before launch and move back after exit
    (`[GENERAL]`, `[BEFORE]`, `[AFTER]`). It moves only
    what the list names. A store the list misses stays on
    the host. PAL has the same shape: the trace inventory
    (doc 07) decides the quality of the package, not the
    launcher. yaP configs also name the yaP version they
    target; a config for one version may fail on another.
    Source: http://rolandtoth.hu/yaP/ and the Portable
    Freeware forum configs (read 2026-12-08).
29. **Side-by-side versions delete a whole failure
    class.** Zero Install unpacks each version of a
    program into its own folder. Versions never overwrite
    each other, and installs are side-effect free. A feed
    also names a digest of the exact file tree; a changed
    tree fails the digest check. PAF upgrades replace
    `App\` in place instead — that is why the `Data\`
    split and the hash checks carry so much weight here
    (docs 01, 21, 22). Zero Install is a distribution
    system, not a PAF tool; take the design lessons only.
    Source: 0install man page and project notes
    (read 2026-12-08).

### Trust and staleness

18. **Check activity before you trust an example.** An
    archived or dead repo freezes the format version and
    the tool versions with it. `mrahs/portable-apps` is
    archived. ThumbApps last updated in 2019. Learn layout
    from such repos if you must, then reconcile every value
    against Format 3.9 (docs 01–04).
    Source: SEAN's directory (Part B). **Unverified** in
    this pass; no live check was run on these two repos.
19. **Read every line of borrowed launcher code.** PAL
    launchers are NSIS. `Custom.nsh` and installer custom
    code are NSIS scripts. Older projects used AutoIt and
    AutoHotkey launchers. A script from a forum, a toolkit
    fork, or an example repo is untrusted code until you
    read it (doc 18). The Development Toolkit fork and the
    `sheabunge/PortableApps` example files are starting
    points, not ground truth.
    Source: Part B directory; `../AGENTS.md` security rules.
20. **Catalogs find candidates; they do not prove
    behaviour.** The Wikipedia list and the catalog pages
    can hold old or weak entries (Part B). Use them to find
    apps and notes. Then prove the app's behaviour on a
    clean machine with a before/after trace (doc 07)
    before you package it.
    Source: Part B directory; doc 07.

## Verification status

Checked live on 2026-12-08: the PortableApps.com
development page, the PortableApps GitHub org page, the PAL
manual installer chapter, the Portapps contribute page and
core repo summaries, winPenPack pages and its SourceForge
interview, Portable Freeware entries (OBS Studio, Google
Chrome Portable, Free Download Manager, Universal
Extractor 2), the GitPortable issue, two PortableApps
forum threads, the pac-man repo, wiki, and commit history,
the DiscordPortable and GitHubDesktopPortable READMEs,
the ASuite repo and its build docs, yaP's site and forum
configs, and the Zero Install man page and project notes.

Not checked live in this pass: `mrahs/portable-apps`,
ThumbApps, the 3D1T0R Development Toolkit fork,
PoRTAPPzMOd, the Portable Flatpak experiment, the
catalogs other than Portable Freeware, the Portable
Application Launcher (Python/Tkinter) repo, and the sites
in "More sites and projects" other than yaP and Zero
Install. Their state in Part B is as SEAN supplied it.
Treat those entries as **Unverified**.

Windows runtime behaviour of every package named here is
**Unverified** from this machine, as always (doc 08).

## Part B — The directory (as supplied, 2026-12-08)

Grouped by how useful each site is for **development**,
**packaging examples**, or simply **finding portable apps**.
Some are old or inactive, so check their recent activity
before relying on them.

### Development, packaging, and project repositories

- [PortableApps.com development](https://portableapps.com/development) — official development tools and guidance for PortableApps.com Format (PAF).
- [PortableApps.com forums](https://portableapps.com/forums) — community discussions, including packaging and app development.
- [PortableApps.com SourceForge project](https://sourceforge.net/projects/portableapps/) — project code, including development tools, installers, and launcher-related material.
- [PortableApps organization on GitHub](https://github.com/PortableApps) — browse repositories for source, examples, and app projects.
- [PortableApps Development Toolkit fork](https://github.com/3D1T0R/PortableApps.com-DevelopmentToolkit) — a community copy of the development toolkit.
- [PortableApps example launcher files](https://github.com/sheabunge/PortableApps) — repository with example PortableApps launcher configuration files.
- [PortableApps launchers collection](https://github.com/mrahs/portable-apps) — launcher examples; this repository is archived, so treat it as a historical reference.
- [Portapps](https://portapps.io/) — portable Windows apps and a framework for building them.
- [Portapps GitHub organization](https://github.com/portapps) — source repositories and build recipes; some projects are archived, so check repository status.
- [winPenPack documentation and downloads](https://www.winpenpack.com/en/) — portable software, launcher resources, tutorials, and community material.
- [winPenPack on SourceForge](https://sourceforge.net/projects/winpenpack/) — project files and code; its site describes X-Launcher and app portabilization resources.
- [winPenPack's portable-app development interview](https://openoffice.apache.org/blog/x_apacheopenoffice_a_portable_applications.html) — background on its approach to making and packaging portable apps.
- [NSIS](https://nsis.sourceforge.io/) — installer scripting system used in many Windows packaging projects.
- [NSIS GitHub repository](https://github.com/NSIS-Dev/NSIS) — source and development activity for NSIS.
- [AutoIt](https://www.autoitscript.com/site/autoit/) — Windows automation/scripting often used in launcher and packaging workflows.
- [AutoHotkey](https://www.autohotkey.com/) — scripting language useful for Windows utility and launcher projects.
- [PoRTAPPzMOd GitHub project](https://github.com/portappzmod/portappzmod.github.io) — a small project describing portable-app wrappers for Windows.
- [Portable Flatpak experiment](https://github.com/burtvadr/Portable-Flatpak) — an experimental project exploring portable Flatpak use; it is not an official Flatpak feature.
- [Google Chrome Portable maker for Linux](https://github.com/shivamgoyal15/Google-Chrome-Portable-maker-for-linux) — a Linux-focused portability script referenced in a Flatpak discussion.

### Portable-app catalogs and collections

- [Portable Freeware](https://www.portablefreeware.com/) — long-running catalog with notes about portable versions and behavior.
- [ThumbApps](https://www.thumbapps.org/) — portable app releases, including configuration/source files; its SourceForge listing shows a last update in 2019, so it may be dated.
- [ThumbApps on SourceForge](https://sourceforge.net/projects/thumbapps/) — project files and package listings.
- [PortableApps.com app directory](https://portableapps.com/apps) — official app catalog and examples of apps packaged in PAF.
- [PendriveApps](https://pendriveapps.com/) — reviewed and categorized portable software listings.
- [SnapFiles portable-app directory](https://www.snapfiles.com/features/portable-apps.html) — searchable portable software catalog.
- [Gizmo's Freeware portable software list](https://www.techsupportalert.com/best-free-portable-programs.htm) — categorized freeware recommendations.
- [WinPenPack downloads](https://www.winpenpack.com/en/download.php) — portable apps, launchers, documentation, and development-related downloads.
- [SourceForge portable software projects](https://sourceforge.net/directory/?q=portable%20apps) — search across projects tagged or described as portable.
- [GitHub topic: portable-app](https://github.com/topics/portable-app) — community repositories tagged as portable apps.
- [GitHub topic: portable-software](https://github.com/topics/portable-software) — broader collection of portable-software projects.
- [Wikipedia's portable software list](https://en.wikipedia.org/wiki/List_of_portable_software) — broad, community-maintained index; entries may be outdated or unevenly sourced.

### More GitHub repositories

- [PortableApps.com Launcher](https://github.com/PortableApps/Launcher) — official launcher source; helps package apps in PortableApps.com Format.
- [pac-man](https://github.com/daemondevin/pac-man) — a newer PortableApps compiler and management project. Its README documents packaging and launcher behavior.
- [ASuite](https://github.com/salvadorbs/Asuite) — open-source portable Windows launcher, with build and contribution instructions.
- [GitHub Desktop Portable](https://github.com/daemondevin/GitHubDesktopPortable) — a PAF-format package; a real-world packaging example.
- Portable Application Launcher — a small Python/Tkinter launcher project; a basic launcher example. (Repo link not verified in this pass.)
- [Portapps repositories](https://github.com/portapps) — portable Windows app projects and packaging recipes. Check individual repositories for maintenance status.
- [PortableApps GitHub organization](https://github.com/PortableApps) — browse the org's repositories for official tools and package sources.

### More sites and projects

- LiberKey — portable-app suite, launcher, catalog, and community resources. (Site link not verified in this pass.)
- SyMenu — portable launcher with an app catalog and tools for adding programs. (Site link not verified in this pass.)
- NirLauncher — launcher and catalog for NirSoft's portable Windows utilities. (Site link not verified in this pass.)
- Sysinternals Suite — Microsoft's utility collection; an example of a portable suite, not a packaging-development site. (Site link not verified in this pass.)
- [Zero Install](http://0install.net/) — software distribution and installation system with documentation and source code.
- Lupo PenSuite — portable software suite and launcher; historical material and projects such as ASuite. (Site link not verified in this pass.)
- Portable Start Menu — portable application launcher. (Site link not verified in this pass.)
- [yaP — yet another Portablizer](http://rolandtoth.hu/yaP/) — a DIY-style portablization tool; verify downloads and documentation are still available before relying on it.
- PStart — older portable launcher; a historical reference more than an actively developed tool. (Site link not verified in this pass.)
- WinInizio PenSuite — another portable suite/launcher project; check current availability and activity. (Site link not verified in this pass.)
- Geek.Menu — a PortableApps.com Platform fork; an older project, treat as archival. (Site link not verified in this pass.)

For actual packaging work, the best starting points are
PortableApps' development materials, Portapps' build
repositories, and winPenPack's documentation. For every
third-party package, inspect the source and license and
verify that the app is still maintained before distributing
it.
