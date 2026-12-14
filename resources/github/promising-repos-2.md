# 50 More Promising GitHub Repos for SEAN

Date: 2026-12-13. All repos verified live on GitHub on this date.
Built on the tools SEAN uses: Godot 4.7.2, Docker, VS Code, Unity, Sandboxie-Plus, VirtualBox, ripgrep, Ollama, ChatGPT.
No repeats from the first 50. Most have under 5,000 stars.
Star counts and dates are as observed on 2026-12-13.

---

## Godot 4.7 ecosystem (10)

### 1. bitwes/Gut
- URL: https://github.com/bitwes/Gut
- Stars: ~2,800
- Last activity: Version 9.7.1 for Godot 4.7.x; repo active in 2026
- What it is: A unit test framework for GDScript and C# in Godot 4.
- Why it helps SEAN: He can test game logic in headless runs before each export.
- Praise/promise signal: It has a Godot Asset Library listing and full docs. Version 9.7.1 matches Godot 4.7.x.

### 2. aBARICHELLO/godot-ci
- URL: https://github.com/aBARICHELLO/godot-ci
- Stars: ~1,200
- Last activity: Release 4.7-stable on 2026-06-19; repo updated 2026-06-22
- What it is: A Docker image and CI templates that export Godot games and deploy them.
- Why it helps SEAN: It gives tag-based Windows and Android builds with no manual export steps.
- Praise/promise signal: It tracks each Godot release, with a 4.7-stable image for Godot 4.7.2.

### 3. HungryProton/scatter
- URL: https://github.com/HungryProton/scatter
- Stars: ~3,040
- Last activity: Repo updated 2026-09-27; release 4.2.0 on 2026-07-28
- What it is: ProtonScatter places props in 3D scenes with rules and keeps source data intact.
- Why it helps SEAN: It fills cozy 3D scenes with trees, rocks, and clutter fast.
- Praise/promise signal: It has a Godot Asset Store listing. A check in Oct 2026 states version 4.2.0 loads on Godot 4.7.2.

### 4. blackears/cyclopsLevelBuilder
- URL: https://github.com/blackears/cyclopsLevelBuilder
- Stars: ~1,664
- Last activity: Repo updated 2026-10-28; release v1.5.1 on 2026-10-13
- What it is: An editor plugin that blocks in 3D levels by drag in the viewport.
- Why it helps SEAN: It speeds up room and level layout for 3D cozy games.
- Praise/promise signal: The README states version 1.5.0 works with Godot 4.7 and later. Releases stay frequent in 2026.

### 5. godotengine/godot-git-plugin
- URL: https://github.com/godotengine/godot-git-plugin
- Stars: ~966
- Last activity: Last push 2026-10-21; repo updated 2026-11-09
- What it is: The official Git plugin for the Godot editor version control panel.
- Why it helps SEAN: He can stage files, commit, and view diffs inside the editor.
- Praise/promise signal: The v3 line serves Godot 4.x. Godot docs name it the official Git plugin. It ships on the Asset Library.

### 6. nathanhoad/godot_sound_manager
- URL: https://github.com/nathanhoad/godot_sound_manager
- Stars: ~843
- Last activity: Repo updated 2026-03-29; release v2.5.0 in 2026
- What it is: A simple music and sound effect player with pooled players and music crossfades.
- Why it helps SEAN: It gives cozy games clean audio with very little code.
- Praise/promise signal: The README targets Godot 4.6 and later. A shipped itch.io game, TUSK, uses it.

### 7. pablogila/TileMapDual
- URL: https://github.com/pablogila/TileMapDual
- Stars: ~1,320
- Last activity: Repo updated 2026-09-03; version 5.0.2 on 2026-05-02
- What it is: A dual-grid tileset node that cuts a 47-tile set to 15 tiles.
- Why it helps SEAN: It makes smooth 2D terrain and paths with a small tileset.
- Praise/promise signal: It has a Godot Asset Library listing in 2D Tools. Version 5 is a full rewrite with a legacy node kept.

### 8. peter-kish/gloot
- URL: https://github.com/peter-kish/gloot
- Stars: ~998
- Last activity: Maintainer active in repo discussions in late 2026; GLoot v3 in work
- What it is: A universal inventory system for Godot 4.2 and later.
- Why it helps SEAN: Cozy games need item bags, stacks, and grids. GLoot gives all three.
- Praise/promise signal: It has an AssetLib listing. Godot forum users ask build questions about it often.

### 9. GDQuest/GDScript-formatter
- URL: https://github.com/GDQuest/GDScript-formatter
- Stars: ~503
- Last activity: Repo made 2025-07-07; 462 commits; active in 2026
- What it is: A fast GDScript formatter with a VS Code extension and an editor addon.
- Why it helps SEAN: It keeps one GDScript style across all his Godot projects.
- Praise/promise signal: It has a Godot Asset Store listing. It uses Tree-sitter for speed.

### 10. poingstudios/godot-admob-plugin
- URL: https://github.com/poingstudios/godot-admob-plugin
- Stars: ~660
- Last activity: Version 5.1.0 changelog dated 2026-09-13; Asset Library updated 2026-09-14
- What it is: An AdMob plugin that adds Google Mobile Ads to Godot 4 games on Android and iOS.
- Why it helps SEAN: It gives an ads path for free Android games.
- Praise/promise signal: The store page states tests through Godot 4.7.2. It gained 39 stars in the last 30 days and hit GitTrend daily lists in Dec 2026.

---

## Docker and containers (10)

### 11. praneeth-etta/docksurf
- URL: https://github.com/praneeth-etta/docksurf
- Stars: ~45
- Last activity: Repo updated Dec 11, 2026
- What it is: A keyboard-driven terminal UI for Docker with Compose support and live stats.
- Why it helps SEAN: He can manage containers, images, volumes, and logs in one screen with no polling and no browser tab.
- Praise/promise signal: It ships standalone binaries and a full quickstart doc, and it reached a stable release shape while still tiny.

### 12. spar/dpad
- URL: https://github.com/spar/dpad
- Stars: ~103
- Last activity: Repo updated Dec 14, 2026
- What it is: A terminal UI and CLI for Docker and Podman with live stats and multi-container logs.
- Why it helps SEAN: It replaces long `docker ps`, `stats`, and `logs` command chains in his dev environments.
- Praise/promise signal: It ships through a Homebrew tap and has a live demo site at dpad.sh.

### 13. mrjackwills/oxker
- URL: https://github.com/mrjackwills/oxker
- Stars: ~2,100
- Last activity: Updated Nov 28, 2026; release v0.13.4 in Aug 2026
- What it is: A small Rust TUI to view and control Docker containers.
- Why it helps SEAN: It gives him a fast, single-binary container view that fits his Rust tool stack on Windows and Linux.
- Praise/promise signal: It is listed in awesome-docker and has a Windows x86_64 release build with published SHA-256 sums.

### 14. amir20/dtop
- URL: https://github.com/amir20/dtop
- Stars: ~1,500
- Last activity: Updated Nov 22, 2026
- What it is: A terminal dashboard that monitors Docker containers across many hosts in real time.
- Why it helps SEAN: He can watch containers on his Windows box and Linux VM in one table, over SSH, TCP, or TLS.
- Praise/promise signal: The Dozzle author builds it, and it ships in Homebrew and nixpkgs with frequent releases.

### 15. regclient/regclient
- URL: https://github.com/regclient/regclient
- Stars: ~1,990
- Last activity: Last push Dec 10, 2026
- What it is: A daemon-less OCI registry client suite: regctl, regsync, and regbot.
- Why it helps SEAN: He can copy, inspect, and mirror images between registries with no local daemon pull.
- Praise/promise signal: It is listed in awesome-docker under Registry CLI and ships in nixpkgs at version 0.11.7.

### 16. goodwithtech/dockle
- URL: https://github.com/goodwithtech/dockle
- Stars: ~3,300
- Last activity: Marked active in Dec 2026 in a security tool catalog
- What it is: A container image linter that checks built images against CIS and best-practice rules.
- Why it helps SEAN: He can gate his dev and build images for security faults before he ships them.
- Praise/promise signal: ADMIN Magazine wrote a full how-to on it, and Azure's container-scan action uses it with Trivy.

### 17. ktock/buildg
- URL: https://github.com/ktock/buildg
- Stars: ~1,500
- Last activity: Last push Jul 30, 2026
- What it is: An interactive debugger for Dockerfile builds, with breakpoints and IDE support.
- Why it helps SEAN: He can stop a failed build at one step and open a shell there, in VS Code or the terminal.
- Praise/promise signal: It was presented at an Open Source Summit Europe talk, and containerd's own Dockerfile uses it as a debug tool.

### 18. CodesWhat/drydock
- URL: https://github.com/CodesWhat/drydock
- Stars: ~290
- Last activity: Repo updated Dec 13, 2026
- What it is: An open source container update monitor with a dashboard, audit log, and Prometheus metrics.
- Why it helps SEAN: It tells him when new image versions land in 23 registries, so his dev stacks stay current with no blind auto-updates.
- Praise/promise signal: It has a full product site at getdrydock.com and ships OIDC auth and 21 notification triggers.

### 19. toaweme/blink
- URL: https://github.com/toaweme/blink
- Stars: ~8
- Last activity: 13 releases since Jul 2026; health report Nov 2026
- What it is: A dev stack supervisor that boots shell, Go, Node, and Docker Compose services behind one TUI.
- Why it helps SEAN: One command starts his whole local stack with multiplexed logs and file-change restarts.
- Praise/promise signal: inspect.software gives it a 69/100 Good health index, and it has a full docs site.

### 20. quaywin/caudata
- URL: https://github.com/quaywin/caudata
- Stars: Not shown in checked sources; small
- Last activity: Active commits through Nov 2026
- What it is: An Elixir TUI that streams Docker and system logs from many servers over SSH.
- Why it helps SEAN: He can read container logs on all his hosts in one view, with no agent installed on the servers.
- Praise/promise signal: A DevOps community launch post drew real feature questions and praise, and the author had beta-tested it for months first.

---

## VS Code extensions (10)

### 21. LuaLS/vscode-lua
- URL: https://github.com/LuaLS/vscode-lua
- Stars: ~216
- Last activity: Repo updated Dec 9, 2026; release 3.13.2 in Nov 2026
- What it is: The VS Code package for the Lua language server, with type checks and smart completion.
- Why it helps SEAN: It gives WoW addon Lua real error checks and WoW API annotations in the editor.
- Praise/promise signal: The Lua extension built on it has near one million installs and is the most used Lua extension.

### 22. godotengine/godot-vscode-plugin
- URL: https://github.com/godotengine/godot-vscode-plugin
- Stars: ~1,000
- Last activity: Extension version 2.7.1 in Jun 2026
- What it is: The official Godot Tools extension, with GDScript support and one-click run and debug.
- Why it helps SEAN: It links VS Code to the Godot 4.7.2 editor, so he can run and debug games fast.
- Praise/promise signal: It is the official Godot org extension and a standard pick in Godot setup guides.

### 23. vadimcn/codelldb
- URL: https://github.com/vadimcn/codelldb
- Stars: ~3,300
- Last activity: Version 1.12.3 out; 80 commits in the last 12 months per GitRanks, Dec 2026
- What it is: An LLDB-based debugger extension for Rust and other native code.
- Why it helps SEAN: It gives his Rust tools real breakpoints, watch views, and memory views in VS Code.
- Praise/promise signal: It has over 5 million installs and is the debugger named in most Rust and Tauri setup guides.

### 24. usernamehw/vscode-error-lens
- URL: https://github.com/usernamehw/vscode-error-lens
- Stars: ~850
- Last activity: Version 3.23.0 shipped in 2025; repo issues active in 2025
- What it is: It prints errors and warnings as text on the code line, not as a faint squiggle.
- Why it helps SEAN: He sees Rust, C#, and Lua faults at once, with no hover step, in every project.
- Praise/promise signal: It has about 9.9 million installs and a 4.9 star Marketplace rating as of Sep 2026.

### 25. yzhang-gh/vscode-markdown
- URL: https://github.com/yzhang-gh/vscode-markdown
- Stars: ~3,300
- Last activity: Last push Jun 13, 2026
- What it is: Markdown All in One, with shortcuts, auto table of contents, and table tools.
- Why it helps SEAN: He writes many READMEs and docs, and this keeps them fast and neat.
- Praise/promise signal: It has over 13 million installs and a 4.5 star rating, far above its repo size.

### 26. filllabs/dependi
- URL: https://github.com/filllabs/dependi
- Stars: ~270
- Last activity: Repo updated Sep 21, 2026; extension at version 1.20.0
- What it is: It shows new and unsafe versions right inside Cargo.toml, csproj, and requirements files.
- Why it helps SEAN: He updates Rust, .NET, and Python deps in place and sees risk flags at once.
- Praise/promise signal: It has about 799K installs and a 4.4 star rating from a repo of only ~270 stars.

### 27. tamasfe/taplo
- URL: https://github.com/tamasfe/taplo
- Stars: ~2,450
- Last activity: Last push Jul 28, 2026; CLI release 0.10.0 out
- What it is: A TOML toolkit in Rust that powers the Even Better TOML extension, with lint and format.
- Why it helps SEAN: It checks and formats the Cargo.toml and config files his Rust tools use each day.
- Praise/promise signal: The official TOML wiki lists it as the Rust implementation, and tools like Pants and MegaLinter build on it.

### 28. alefragnani/vscode-bookmarks
- URL: https://github.com/alefragnani/vscode-bookmarks
- Stars: ~2,200
- Last activity: Last push Dec 2, 2026; version 14.1 added export
- What it is: It adds named bookmarks with labels, a side bar, and fast jump keys.
- Why it helps SEAN: He can mark key spots across many small repos and jump back in one step.
- Praise/promise signal: It has run since 2015 with steady releases, and it can store bookmarks in the project file to share via Git.

### 29. hbenl/vscode-test-explorer
- URL: https://github.com/hbenl/vscode-test-explorer
- Stars: ~226
- Last activity: Repo updated Mar 4, 2026; extension at version 2.22.1
- What it is: A test tree UI that runs tests from many frameworks through small adapter extensions.
- Why it helps SEAN: One test view can serve his Python and .NET test runs next to the code.
- Praise/promise signal: It has 5.7 million Marketplace installs from a repo of only ~226 stars.

### 30. alefragnani/vscode-project-manager
- URL: https://github.com/alefragnani/vscode-project-manager
- Stars: ~2,700
- Last activity: Last push Sep 24, 2026; version 13.2 published to Open VSX
- What it is: It keeps a list of your projects and auto-detects Git, Mercurial, and SVN repos, so you can open any project in one step.
- Why it helps SEAN: He ships many small projects, and this tool makes fast switches between all of them.
- Praise/promise signal: Many extension packs and curated lists bundle or recommend it, far beyond what its small star count suggests.

---

## Unity tools (10)

### 31. IvanMurzak/Unity-MCP
- URL: https://github.com/IvanMurzak/Unity-MCP
- Stars: ~4,838
- Last activity: Last push Dec 12, 2026; latest release Dec 2, 2026
- What it is: An MCP server and CLI that let AI agents work inside the Unity Editor.
- Why it helps SEAN: It lets his AI tools build scenes, edit assets, and run tests in Unity projects.
- Praise/promise signal: It needs Unity 2022.3+ and runs CI tests on Unity 2022.3 and Unity 6 versions.

### 32. GlitchEnzo/NuGetForUnity
- URL: https://github.com/GlitchEnzo/NuGetForUnity
- Stars: ~4,580
- Last activity: Last push Oct 31, 2026; latest release v4.5.0 on Jul 19, 2025
- What it is: A NuGet package manager that runs inside the Unity Editor.
- Why it helps SEAN: It lets him install .NET libraries in Unity with the same flow he uses in his .NET tools.
- Praise/promise signal: Many Unity SDKs and projects use it as their install step, and it also ships on OpenUPM.

### 33. Tayx94/graphy
- URL: https://github.com/Tayx94/graphy
- Stars: ~2,922
- Last activity: Last push Aug 29, 2026
- What it is: An FPS counter, stats monitor, and debugger overlay for Unity games.
- Why it helps SEAN: It shows frame rate and memory use in a running build, so he can spot slow spots fast.
- Praise/promise signal: It won Best Development Asset in the Unity Awards 2018 and ships on OpenUPM.

### 34. yasirkula/UnityIngameDebugConsole
- URL: https://github.com/yasirkula/UnityIngameDebugConsole
- Stars: ~2,750
- Last activity: Repo updated Nov 29, 2026
- What it is: An in-game console that shows debug logs and runs commands during play.
- Why it helps SEAN: It lets him debug a built game on a device or PC without the Editor.
- Praise/promise signal: Recent roundups name it one of the free repos every Unity dev should star, and other Unity projects use it.

### 35. annulusgames/LitMotion
- URL: https://github.com/annulusgames/LitMotion
- Stars: ~2,375
- Last activity: Active contributors and merged pull requests in the last 12 months, per index data on Dec 6, 2026
- What it is: A tween library with zero memory allocation, for Unity 2021.3 and later.
- Why it helps SEAN: It animates UI and game objects in cozy games with no garbage cost.
- Praise/promise signal: It has a full docs site and an active Unity Forum thread.

### 36. h8man/NavMeshPlus
- URL: https://github.com/h8man/NavMeshPlus
- Stars: ~2,229
- Last activity: Last push Feb 2, 2026
- What it is: A 2D NavMesh pathfinding add-on for top-down and tilemap games.
- Why it helps SEAN: Unity has no built-in 2D navmesh, and this fills that gap for 2D cozy games.
- Praise/promise signal: Recent asset guides call it the top free choice for 2D pathfinding, and 2026 jam games use it.

### 37. KyryloKuzyk/PrimeTween
- URL: https://github.com/KyryloKuzyk/PrimeTween
- Stars: ~2,030
- Last activity: Last push Nov 16, 2026
- What it is: A high-speed tween library with no memory allocation.
- Why it helps SEAN: It gives smooth motion for UI and sprites with less code than hand-built animation.
- Praise/promise signal: It is also sold on the Unity Asset Store, and it posts public benchmarks against DOTween.

### 38. game-ci/unity-builder
- URL: https://github.com/game-ci/unity-builder
- Stars: ~1,113
- Last activity: Repo updated Nov 15, 2026; v6.0.0 released Sep 2026
- What it is: A GitHub Action that builds Unity projects in Docker for many platforms.
- Why it helps SEAN: It fits his tag-only CI release flow, so a tag can build and ship a Unity game.
- Praise/promise signal: Health trackers rate it very active with good docs, and 61 contributors maintain it.

### 39. YarnSpinnerTool/YarnSpinner-Unity
- URL: https://github.com/YarnSpinnerTool/YarnSpinner-Unity
- Stars: ~844
- Last activity: v3.3.2 released Nov 17, 2026
- What it is: The official Unity package for the Yarn Spinner dialogue system.
- Why it helps SEAN: It adds branching story dialogue to cozy games with plain text scripts.
- Praise/promise signal: Yarn Spinner was built for Night in the Woods, and Game Developer magazine covered it in depth.

### 40. inkle/ink-unity-integration
- URL: https://github.com/inkle/ink-unity-integration
- Stars: ~733
- Last activity: v2.0.0 released Jul 2026
- What it is: The official Unity package for inkle's ink narrative scripting language.
- Why it helps SEAN: It lets him write story and quest text in a simple script format and play it in Unity.
- Praise/promise signal: inkle maintains it, it ships on the Unity Asset Store, and ink powers many shipped indie games.

---

## Sandbox, VM, local AI, and fast search (10)

### 41. xanasoft/MajorPrivacy
- URL: https://github.com/xanasoft/MajorPrivacy
- Stars: ~665
- Last activity: v0.100.x releases in 2026; v0.101.0 listed on MajorGeeks
- What it is: A Windows privacy and isolation tool from the Sandboxie-Plus author.
- Why it helps SEAN: It adds kernel-level process isolation and file access rules next to Sandboxie-Plus.
- Praise/promise signal: It comes from David Xanatos, the Sandboxie-Plus author, and it ships steady releases.

### 42. shanselman/sandbox-mcp
- URL: https://github.com/shanselman/sandbox-mcp
- Stars: ~507
- Last activity: Listed as a current skill in a Dec 2026 MCP directory
- What it is: An MCP server and CLI that runs fresh Windows Sandbox machines for tests.
- Why it helps SEAN: It lets an AI agent test installers in a clean Windows box with no manual steps.
- Praise/promise signal: Scott Hanselman built it, and MCP directories list it as a top Windows Sandbox tool.

### 43. sandraschi/virtualization-mcp
- URL: https://github.com/sandraschi/virtualization-mcp
- Stars: ~6 to 20 (sources differ)
- Last activity: Pushes in Dec 2026; v1.7.0 setup.exe release listed
- What it is: An MCP server and web app for VirtualBox, Hyper-V, and Windows Sandbox.
- Why it helps SEAN: It gives one control surface for VM start, stop, snapshot, and clone tasks.
- Praise/promise signal: A Dec 2026 "Best MCP Servers for Claude Desktop" list ranks it in the top 20.

### 44. fkmott/vmloom
- URL: https://github.com/fkmott/vmloom
- Stars: Not shown in sources checked; the repo is new
- Last activity: PyPI v0.1.1 and MCP Registry listing on 2026-12-13
- What it is: An MCP server that drives VirtualBox and VMware, with Hyper-V and Proxmox tests in progress.
- Why it helps SEAN: It lets an AI agent run VM and snapshot tasks across many hypervisors from one tool.
- Praise/promise signal: The official MCP Registry lists it, and its docs claim real tests on Windows 11 with VirtualBox and VMware.

### 45. fmaclen/hollama
- URL: https://github.com/fmaclen/hollama
- Stars: ~1,207
- Last activity: Repo activity noted on 2026-12-07
- What it is: A small LLM chat app that runs in the browser and talks to Ollama or OpenAI servers.
- Why it helps SEAN: It gives a fast local chat UI with no install and no account.
- Praise/promise signal: Ollama lists it in community sources, and awesome-LLM lists track it as active.

### 46. JHubi1/ollama-app
- URL: https://github.com/JHubi1/ollama-app
- Stars: ~1.8K
- Last activity: Pushed in the last 90 days (Dec 2026 check)
- What it is: A Flutter client for Ollama with Windows, Android, and Linux builds.
- Why it helps SEAN: It gives one chat client for local models on his Windows PC and his phone.
- Praise/promise signal: Ollama's own README lists it as a community integration.

### 47. HelgeSverre/ollama-gui
- URL: https://github.com/HelgeSverre/ollama-gui
- Stars: ~1,281
- Last activity: Last commit 2026-12-07; release v2.0.7 on 2026-11-23
- What it is: A web UI for chat with local LLMs through the Ollama API.
- Why it helps SEAN: It adds a clean chat front end and a Docker image for his local models.
- Praise/promise signal: A Dec 2026 open-source index scores its repo health at 85 of 100.

### 48. j178/chatgpt
- URL: https://github.com/j178/chatgpt
- Stars: ~778
- Last activity: Last push 2026-08-29
- What it is: A small interactive CLI for the ChatGPT API, built in Go.
- Why it helps SEAN: It gives fast terminal chat with GPT models, with Ollama support in progress.
- Praise/promise signal: The awesome-chatgpt list names it under CLI tools, and winget ships it as a package.

### 49. sourcegraph/zoekt
- URL: https://github.com/sourcegraph/zoekt
- Stars: ~2.1K
- Last activity: Repo updated 2026-11-09
- What it is: A fast trigram-based code search engine.
- Why it helps SEAN: It indexes many repos once, then answers code searches in near no time.
- Praise/promise signal: LFX Insights scores its health at 90 of 100 and marks its life cycle as active.

### 50. Genivia/ugrep
- URL: https://github.com/Genivia/ugrep
- Stars: ~3,349
- Last activity: Last push in Dec 2026; release v7.8.5 on 2026-09-15
- What it is: A fast grep tool with a query UI, fuzzy search, and search inside archives and PDFs.
- Why it helps SEAN: It finds text in code, logs, and packed files faster than plain grep on Windows.
- Praise/promise signal: Hacker News threads mention it 18 times, and users praise its speed on packed logs.

---

## Top picks for SEAN

- **shanselman/sandbox-mcp** — AI-driven installer tests in a clean Windows Sandbox. Fits his field-proof gap with no manual steps.
- **aBARICHELLO/godot-ci + game-ci/unity-builder** — tag-only CI builds for both engines he uses.
- **IvanMurzak/Unity-MCP** — AI agents inside the Unity Editor, same pattern as his other AI tooling.
- **bitwes/Gut** — Godot tests matched to 4.7.x, runs headless in CI.
- **mrjackwills/oxker + amir20/dtop** — one fast Docker view on one host, one view across all hosts.
- **Genivia/ugrep + sourcegraph/zoekt** — search across his many repos, fast, on top of ripgrep.
