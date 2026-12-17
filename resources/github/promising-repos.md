# 50 Promising GitHub Repos for SEAN

Date: 2026-12-13. All repos verified live on GitHub on this date.
Rule for the list: small userbase, active, praised. Most have under 5,000 stars.
Star counts and dates are as observed on 2026-12-13.

## Windows desktop dev (10)

1. **velopack/velopack** — https://github.com/velopack/velopack
   Stars: ~2,500. Active: Dec 2026.
   It is an installer and auto-update framework for desktop apps.
   It builds an installer, delta updates, and a portable package from build output in one command. Big apps such as osu! use it.

2. **freya-rs/freya** — https://github.com/freya-rs/freya
   Stars: ~3,499. Active: Dec 2026.
   It is a native, declarative GUI library for Rust, powered by Skia, with no WebView.
   It gives Rust tools a custom look, such as a black and red theme, with no browser engine. It got a Hacker News project mention in Nov 2026.

3. **DEEIX-AI/cpui** — https://github.com/DEEIX-AI/cpui
   Stars: ~2,035. Active: Dec 2026.
   It is a native UI framework for Rust desktop apps that renders on the CPU, with no GPU need.
   It runs on Windows 10, uses little memory, and ships 40+ widgets such as tables, trees, and dialogs. It gained over 2,000 stars while still new.

4. **Dirkster99/AvalonDock** — https://github.com/Dirkster99/AvalonDock
   Stars: ~1,767. Active: Nov 2026.
   It is a WPF docking layout library for document and tool windows, with dark and light themes.
   It gives complex .NET tools an IDE-style docked layout, with MVVM and theme packs built in. Stride, RoslynPad, and DaxStudio use it.

5. **amwx/FluentAvalonia** — https://github.com/amwx/FluentAvalonia
   Stars: ~1,627. Active: Aug 2026.
   It is a Fluent design control library that brings WinUI-style controls to Avalonia apps.
   It gives .NET desktop apps a modern Fluent look with no hand-made control styles. Its NuGet package has about 1.5 million downloads.

6. **NetSparkleUpdater/NetSparkle** — https://github.com/NetSparkleUpdater/NetSparkle
   Stars: ~840. Active: Nov 2026.
   It is a software update framework for .NET apps, with ready UI for WinForms, WPF, and Avalonia.
   It checks an appcast file, shows release notes, and runs a signed installer download for an update. It uses Ed25519 signatures.

7. **Tyrrrz/Onova** — https://github.com/Tyrrrz/Onova
   Stars: ~565. Active: Dec 2026.
   It is a light auto-update framework for .NET desktop apps, made for portable apps sent as archives.
   It can pull updates from GitHub Releases and apply them in place with a small helper program. The same author ships DiscordChatExporter.

8. **TolikPylypchuk/SharpHook** — https://github.com/TolikPylypchuk/SharpHook
   Stars: ~517. Active: Dec 2026.
   It is a .NET library for global keyboard and mouse hooks, plus input and text simulation.
   It powers global hotkeys and input capture in tray tools and small utilities. Apps such as GalaxyBudsClient depend on it.

9. **qian-o/AvalonDock.Themes.WPFUI** — https://github.com/qian-o/AvalonDock.Themes.WPFUI
   Stars: ~54. Active: Sep 2026.
   It is a Fluent light and dark theme pack for AvalonDock, built on WPF UI.
   It gives docked WPF tools a clean Fluent look with no custom theme work. It ships as a NuGet package.

10. **AimesSoft/Bern** — https://github.com/AimesSoft/Bern
    Stars: ~29. Active: Dec 2026.
    It is a Rust UI framework that compiles one codebase to native WinUI 3 on Windows, with no WebView.
    It lets Rust code ship as a true native Windows app, with an ejectable native project. Other builders already ship small apps built with it.

## Installers, packaging, release automation (8)

11. **portapps/portapps** — https://github.com/portapps/portapps
    Stars: ~1,200. Active: Oct 2026.
    It is a set of portable Windows apps, each run by a small Go wrapper that keeps data in its own folder.
    It gives proven portable wrapper patterns to study for .paf.exe builds. A 2025 review praised its clear builds and well-kept catalogue.

12. **DomGries/InnoDependencyInstaller** — https://github.com/DomGries/InnoDependencyInstaller
    Stars: ~740. Active: Dec 2026.
    It is one Inno Setup script that adds 60+ common prerequisites to an installer.
    Installers can fetch .NET or VC++ runtimes and check each file with a SHA-256 hash first. Spotube and DTXManiaNX use it.

13. **Washi1337/AsmResolver** — https://github.com/Washi1337/AsmResolver
    Stars: ~1,139. Active: Nov 2026.
    It is a C# library to read, create, and edit PE files and .NET modules.
    Release checks can read PE version data before publish. It passed one million NuGet downloads, and tools like AssetRipper use it.

14. **miniscruff/changie** — https://github.com/miniscruff/changie
    Stars: ~925. Active: Nov 2026.
    It is a changelog tool that merges small change files into version notes.
    It keeps clean per-version notes for tag-only releases. A DEV Community write-up and editor reviews cover it.

15. **cocogitto/cocogitto** — https://github.com/cocogitto/cocogitto
    Stars: ~1,240. Active: Nov 2026.
    It is a Rust CLI for Conventional Commits and SemVer. It bumps versions, writes changelogs, and makes git tags.
    It can drive the tag step in a tag-only release flow. Editor reviews in 2026 cover the tool.

16. **ncipollo/release-action** — https://github.com/ncipollo/release-action
    Stars: ~1,682. Active: Dec 2026.
    It is a GitHub Action that creates a release and uploads assets to it.
    One step can publish Setup.exe, .paf.exe, and SHA256SUMS.txt on a tag push. Many project workflows use it.

17. **Minionguyjpro/Inno-Setup-Action** — https://github.com/Minionguyjpro/Inno-Setup-Action
    Stars: ~81. Active: Nov 2026.
    It is a GitHub Action that compiles .iss Inno Setup scripts into setup files.
    It fits a tag-only CI flow for Inno Setup projects. Real projects such as ClassIsland and chiaki-ng use it in CI.

18. **lordmulder/stdutils** — https://github.com/lordmulder/stdutils
    Stars: ~66. Active: Dec 2026.
    It is the StdUtils plug-in for NSIS installers.
    It adds helper functions that NSIS scripts can call. The project has run since 2004 and still gets updates.

## Dev productivity and code quality (10)

19. **rvben/rumdl** — https://github.com/rvben/rumdl
    Stars: ~1,720. Active: Dec 2026.
    It is a fast Markdown linter and formatter in Rust.
    It gates README and docs quality in all repos. Firefox, Docker Docs, and Apache Lucene use it.

20. **belav/csharpier** — https://github.com/belav/csharpier
    Stars: ~2,400. Active: Sep 2026.
    It is an opinionated code formatter for C# and XML.
    It gives .NET tools one firm format rule in CI. It reached #5 on GitHub Trending in April 2025.

21. **ouch-org/ouch** — https://github.com/ouch-org/ouch
    Stars: ~3,996. Active: Nov 2026.
    It is one CLI for pack and unpack work in many archive formats.
    It replaces hand-rolled zip and 7z steps in release scripts. Console.dev reviewed it, and major package managers ship it.

22. **JohnnyMorganz/StyLua** — https://github.com/JohnnyMorganz/StyLua
    Stars: ~2,340. Active: Oct 2026.
    It is an opinionated code formatter for Lua and Luau.
    It formats WoW addon Lua code with one firm style. It has a VS Code extension and a GitHub Action.

23. **bnjbvr/cargo-machete** — https://github.com/bnjbvr/cargo-machete
    Stars: ~1,416. Active: Nov 2026.
    It finds unused Rust dependencies in Cargo projects.
    It keeps Rust tools lean and cuts build time. Apache DataFusion projects added it to CI.

24. **rust-cross/cargo-xwin** — https://github.com/rust-cross/cargo-xwin
    Stars: ~676. Active: Nov 2026.
    It cross-compiles Cargo projects to the Windows MSVC target.
    It builds Windows Rust binaries from a Linux machine with no Windows host. Rust forum users recommend it.

25. **rust-cross/cargo-zigbuild** — https://github.com/rust-cross/cargo-zigbuild
    Stars: ~2,737. Active: Dec 2026.
    It compiles Cargo projects with Zig as the linker for cross builds.
    It makes cross builds for Windows and other targets much simpler. The Elastic .NET agent project uses it in its build guide.

26. **rhysd/actionlint** — https://github.com/rhysd/actionlint
    Stars: ~4,464. Active: Dec 2026.
    It is a static checker for GitHub Actions workflow files.
    It catches workflow errors before release CI burns a run. MegaLinter and super-linter bundle it as a standard check.

27. **deterministic-machines/deslop-please** — https://github.com/deterministic-machines/deslop-please
    Stars: ~1,833. Active: Dec 2026.
    It is a Rust linter that flags weak module structure and module cycles.
    It adds architecture checks that Clippy does not give. It grew from 0 to ~1,833 stars in about three weeks and hit GitHub Trending.

28. **cargo-bins/cargo-binstall** — https://github.com/cargo-bins/cargo-binstall
    Stars: ~2,940. Active: Dec 2026.
    It installs Rust tools from prebuilt release files instead of a slow source build.
    It speeds setup of Rust tools on a PC and in CI, and it can fetch tools from GitHub Releases. Dioxus docs recommend it.

## WoW addon dev (10)

29. **wowless/wowless** — https://github.com/wowless/wowless
    Stars: 81. Active: Dec 2026.
    It is a headless WoW client that runs Lua and FrameXML for addon tests.
    Addons can be tested in CI with no game client. It has an active Discord, and other tools build on it.

30. **Osso/wow-ui-sim** — https://github.com/Osso/wow-ui-sim
    Stars: small; about 10 forks seen in Nov 2026. Active: Nov 2026.
    It is a WoW UI simulator that loads and renders addons outside the game.
    It ships Retail and Forever packs, so interface 16001 addons can be tested headless. The ItemTier addon added a wow-ui-sim test suite in its Aug 2026 release notes.

31. **Gethe/wow-ui-source** — https://github.com/Gethe/wow-ui-source
    Stars: 1,117. Active: Dec 2026.
    It is a git mirror of Blizzard UI source for each client track, with a Forever branch.
    Real Forever 1.60.1 API code can be checked before addon code is written. WoWInterface threads and Forever dev guides cite it as the source of truth.

32. **Nevcairiel/HereBeDragons** — https://github.com/Nevcairiel/HereBeDragons
    Stars: 15. Active: Oct 2026.
    It is a small Lua library for WoW map and zone data.
    Catalog and utility addons can get map data with no Ace3 stack. It has about 280K CurseForge downloads, and its new release adds Forever support.

33. **p3lim-wow/LibEditMode** — https://github.com/p3lim-wow/LibEditMode
    Stars: 23. Active: Dec 2026.
    It is a small Lua library that links custom frames to the Edit Mode system.
    Retail addons can let users move frames with the built-in Edit Mode. It stays current with new client patches on CurseForge.

34. **Ketho/vscode-wow-api** — https://github.com/Ketho/vscode-wow-api
    Stars: ~40. Active: Aug 2026.
    It is a VS Code extension that adds WoW API types for LuaLS.
    It gives API checks and auto-complete when addon Lua is edited. Other Forever projects pin this repo as their API type source.

35. **nebularg/actions-luacheck** — https://github.com/nebularg/actions-luacheck
    Stars: 12. Active: 2026.
    It is a GitHub Action that runs luacheck on Lua code in CI.
    Each addon can be linted on each push with one workflow step. WeakAuras and the better-addons.com guide use it as the standard lint step.

36. **spartanui-wow/wow-api-mcp** — https://github.com/spartanui-wow/wow-api-mcp
    Stars: 14. Active: Feb 2026.
    It is an MCP server with WoW API data for AI tools.
    AI help can look up exact functions, events, and enums per client. It holds data for more than 8,000 functions and 1,700 events from the Ketho types.

37. **RdyGaming/hated-wow-mcp** — https://github.com/RdyGaming/hated-wow-mcp
    Stars: ~33. Active: Nov 2026.
    It is an MCP server with 29 tools for WoW addon work.
    It lints Lua per target client and checks TOC files, and it knows Forever as its own flavor. A test site gave version 0.10.1 a grade B in Dec 2026.

38. **JBurlison/WoWAddonAPIAgents** — https://github.com/JBurlison/WoWAddonAPIAgents
    Stars: 78. Active: Nov 2026.
    It is a set of AI agent skills and prompts for WoW addon work.
    It gives AI tools fixed rules for the Lua sandbox, taint, and release checks. Skill stores list it as active, and one scan gave its skills a grade A.

## Game dev — Godot and cozy (12)

39. **nathanhoad/godot_dialogue_manager** — https://github.com/nathanhoad/godot_dialogue_manager
    Stars: ~4,000. Active: Nov 2026.
    It is a branching dialogue editor and runtime addon for Godot 4.
    It adds story and NPC talk to cozy prototypes without new dialogue code each time. It holds a 5.0 rating on itch.io.

40. **limbonaut/limboai** — https://github.com/limbonaut/limboai
    Stars: ~3,200. Active: Sep 2026.
    It is a behavior tree and state machine plugin for Godot 4.
    It gives NPCs and critters clean, reusable behavior in small games. It ships a visual editor, a visual debugger, and full docs.

41. **bitbrain/beehave** — https://github.com/bitbrain/beehave
    Stars: ~3,338. Active: 2026.
    It is a pure GDScript behavior tree addon for Godot 4.
    It adds NPC logic with no custom engine build and no C++ step. It is listed in the Godot Asset Library and has a live runtime debugger.

42. **ramokz/phantom-camera** — https://github.com/ramokz/phantom-camera
    Stars: ~3,451. Active: Dec 2026.
    It is a camera control addon for Godot 4, in the style of Cinemachine.
    It gives smooth follow and framing cameras for kart and top-down games. Press coverage notes steady maintenance and strong community interest.

43. **gaea-godot/gaea** — https://github.com/gaea-godot/gaea
    Stars: ~1,672. Active: Oct 2026.
    It is a graph-based procedural generation addon for Godot 4.
    It can build fresh levels and terrain for replayable cozy prototypes. It has full docs, tutorials, and active contributors.

44. **Maaack/Godot-Game-Template** — https://github.com/Maaack/Godot-Game-Template
    Stars: ~1,783. Active: Dec 2026.
    It is a Godot template with menus, options, pause, credits, and a scene loader.
    It removes the dull setup work from each new small game. It was made for Godot Wild Jam and is listed in the Godot Asset Library.

45. **derkork/godot-statecharts** — https://github.com/derkork/godot-statecharts
    Stars: ~1,632. Active: Jun 2026.
    It is a state charts extension for Godot 4.
    It keeps complex game and UI state clean as a prototype grows. It ships a full manual and an editor debugger.

46. **viniciusgerevini/godot-aseprite-wizard** — https://github.com/viniciusgerevini/godot-aseprite-wizard
    Stars: ~1,400. Active: Nov 2026.
    It is a plugin that imports Aseprite animations into Godot.
    It speeds the pixel-art pipeline for 2D cozy games. It is listed in Awesome Godot and in the Godot Asset Store.

47. **crystal-bit/godot-game-template** — https://github.com/crystal-bit/godot-game-template
    Stars: ~993. Active: Jun 2026.
    It is a generic starter template for Godot games.
    It adds scene loading, pause handling, and CI exports for Windows and web builds. It is listed in Awesome Godot and has a live demo on itch.io.

48. **carenalgas/popochiu** — https://github.com/carenalgas/popochiu
    Stars: ~370. Active: Dec 2026.
    It is a plugin for point-and-click adventure games in Godot.
    It gives rooms, inventory, dialogue, and save/load for calm story games. It has full docs and a public release roadmap.

49. **jame581/GodotPrompter** — https://github.com/jame581/GodotPrompter
    Stars: ~1,037. Active: Dec 2026.
    It gives AI coding agents a set of Godot 4 skills for GDScript and C# work.
    It speeds Godot game work and fits an agent-led build flow. SkillsLLM lists it and notes it passed its security scan.

50. **godot-gdunit-labs/gdUnit4** — https://github.com/godot-gdunit-labs/gdUnit4
    Stars: ~1,300. Active: Nov 2026.
    It is a unit test framework for Godot 4 that runs in the editor and on the command line.
    Godot scenes and scripts can be tested in CI before a game build ships. A 2026 blog post shows a real game project that runs hundreds of tests with it.

## Top picks for SEAN

- **velopack** — one tool for installer, delta updates, and portable package. It fits the release flow best.
- **wowless + wow-ui-sim** — headless addon tests in CI, with Forever packs. No game client needed.
- **cargo-xwin + cargo-zigbuild** — Windows Rust builds from Linux with less pain.
- **actionlint + rumdl** — cheap CI gates for workflows and docs across all repos.
- **NetSparkle / Onova** — GitHub Releases auto-update for the .NET tool family.
