# WinUI and Windows App SDK tooling

Reference catalog of the tools, frameworks, and Visual Studio features used
to build WinUI 3 and Windows App SDK apps, added 2026-12-01. Descriptions are
the catalog entries as supplied; the source links and working notes were
checked against Microsoft Learn, the Windows developer blog, and the
projects' own repositories on 2026-12-01.

Scope note: this is a reference catalog, not an adoption. WinUI 3 remains
banned as a sanctioned stack for this family's own projects (see
[stack-decision-table.md](stack-decision-table.md)); a stack named directly
in a project's brief supersedes that table for that project.

Companion: [winui-tools-to-build.md](winui-tools-to-build.md) — 20 WinUI
developer tools you can build yourself, with delivery formats and MVPs.

## IDEs

- **Visual Studio (2022+):** The recommended IDE for building WinUI and Windows App SDK apps. It includes built-in XAML Hot Reload, Live Visual Tree, and rich debugging features. Current Microsoft Learn quickstarts use Visual Studio 2026 with the **WinUI application development** workload; one-command setup: `winget configure -f https://aka.ms/winui-config`. Source: [Build your first WinUI app](https://learn.microsoft.com/en-us/windows/apps/get-started/start-here?tabs=preview)
- **Visual Studio Code:** A lightweight alternative that supports WinUI development when combined with the .NET SDK, WinUI project templates, and command-line tools. The WinApp VS Code extension (public preview) adds project-aware WinUI XAML IntelliSense and build/run workflows. Source: [What's new: SDK, WinUI, tools](https://learn.microsoft.com/en-us/windows/apps/whats-new/whats-new-for-developers)

## Framework and templates

- **Windows App SDK:** The foundational framework that provides a unified set of APIs and tools for building modern Windows apps with WinUI.
- **WinUI 3 Project Templates (dotnet new):** Open-source project and item templates that let you quickly scaffold new WinUI applications using the dotnet new command. The C# pack is `Microsoft.WindowsAppSDK.WinUI.CSharp.Templates` and includes `winui` (blank), `winui-navview`, `winui-tabview`, `winui-mvvm` (uses CommunityToolkit.Mvvm), `winui-lib`, and `winui-unittest`, plus the experimental `reactor` templates. `winapp new` installs or updates the pack on demand. Source: [Using WinApp CLI with WinUI](https://learn.microsoft.com/en-us/windows/apps/dev-tools/winapp-cli/guides/winui)

## Live tooling in Visual Studio

All four are covered by one Microsoft Learn page: [XAML runtime design tools for WinUI 3](https://learn.microsoft.com/en-us/windows/apps/develop/ui/xaml-runtime-design-tools). They need the app running under the debugger (**F5**); running without debugging (Ctrl+F5) disables them. Note: the Visual Studio XAML Designer (drag-and-drop Design tab) does **not** support WinUI 3 projects — these runtime tools are the replacement.

- **XAML Hot Reload:** Automatically pushes XAML changes to your running app without requiring a restart, enabling a fast edit-reload-inspect loop. Automatic — edit any `.xaml` file while debugging; setting at Tools > Options > Debugging > XAML Hot Reload.
- **Live Visual Tree:** Shows the full runtime element tree of your app, allowing you to select and inspect elements directly during debugging. Open via Debug > Windows > Live Visual Tree.
- **Live Property Explorer:** Displays and lets you edit all properties of a selected element while the app is running, making it easy to test UI changes on the fly. Open via Debug > Windows > Live Property Explorer.
- **XAML Live Preview:** Renders your running app inside Visual Studio so you can inspect it without switching windows, complementing the Live Visual Tree and Live Property Explorer. Open via Debug > Windows > XAML Live Preview.

## Inspection

- **DevTools for WinUI (winui-devtools):** A dedicated tool that lets you inspect a running WinUI 3 app's XAML trees, bindings, and dependency properties, and even leave comments on elements for AI agents to turn into code changes. Ships as part of the Windows App Development CLI: experimental preview in WinApp CLI 0.8, started by `winapp run .` for supported WinUI 3 projects (C# and C++). From the terminal or an agent: `winapp devtools inspect`, `winapp devtools search <text>`, `winapp devtools get-source <selector>`, `winapp devtools get-property <selector> <property>`, `winapp devtools set-property <selector> <property> <value>`, and `winapp devtools comments list`. Live property edits affect the running app only — they do not persist to source. Sources: [Windows App Development CLI v0.8 announcement](https://devblogs.microsoft.com/ifdef-windows/windows-app-development-cli-v0-8/), [What's new: SDK, WinUI, tools](https://learn.microsoft.com/en-us/windows/apps/whats-new/whats-new-for-developers)

## Toolkits and libraries

- **Windows Community Toolkit:** A collection of controls, helpers, and extensions for WinUI 2, WinUI 3, and Uno Platform developers that simplifies common developer tasks. Current development (8.x) is in the `CommunityToolkit/Windows` repository; the old `CommunityToolkit/WindowsCommunityToolkit` repo holds the 7.x UWP-only code. Packages are per-component under `CommunityToolkit.WinUI.*`, with unified namespaces rooted at `CommunityToolkit.WinUI.*`. Source: [Announcing Windows Community Toolkit v8.0](https://devblogs.microsoft.com/ifdef-windows/announcing-windows-community-toolkit-v8-0/)
- **DevWinUI:** A comprehensive package that gathers custom controls, styles, landing pages, and compositions in one place to help you experience WinUI 3 quickly and easily. Repository: `ghost1372/DevWinUI`. NuGet: `DevWinUI` — in v10+ the full package was renamed from `DevWinUI.Controls`, and the resource dictionary path changed to `ms-appx:///DevWinUI/Themes/Generic.xaml`. Uses `Microsoft.Graphics.Win2D` internally. Source: [DevWinUI on NuGet](https://packages.nuget.org/packages/DevWinUI/10.9.0)
- **Microsoft.UI.Reactor:** A library where every control you render is a real WinUI control (Button, TextBox, NavigationView, etc.), offering higher-level building blocks like flex layout, charting, and data grids. A C#-first Model-View-Update (MVU) framework with no XAML and no new renderer. **Experimental:** no support policy, no API guarantees, pre-1.0 API may change. Open source under MIT at `microsoft/microsoft-ui-reactor`; NuGet preview package `Microsoft.UI.Reactor`; scaffold with `winapp new -t reactor -n MyApp`. Sources: [Microsoft.UI.Reactor announcement](https://devblogs.microsoft.com/ifdef-windows/microsoft-ui-reactor-a-c-first-way-to-build-winui-apps/), [project README](https://raw.githubusercontent.com/microsoft/microsoft-ui-reactor/main/README.md)
- **Uno Community Toolkit:** Provides XAML templated controls, layout controls, and various helper classes as part of the Windows Community Toolkit ecosystem. The same Windows Community Toolkit packages serve Uno heads: pick `CommunityToolkit.WinUI.*` for a Windows App SDK / Uno.WinUI head; namespaces stay `CommunityToolkit.WinUI.*`.

## Environment, packaging, and setup

- **Windows App Development CLI (winapp):** A command-line interface for managing Windows SDKs, packaging, app identity, manifests, certificates, and build tools across any app framework. Repository: `microsoft/WinAppCli`; public preview. Install: `winget install Microsoft.WinAppCli` (or `npm install --save-dev @microsoft/winappcli` for Electron projects). Key commands: `winapp new` (scaffold from the official templates), `winapp run` (build, install the matching runtime, register package identity, launch), `winapp init` / `winapp restore` (environment setup for an existing project), `winapp find-ui` (copy-pasteable XAML/C# from WinUI Gallery and the Community Toolkit), `winapp pack` (MSIX), `winapp az-sign` (Azure Trusted Signing, no local PFX). Works across .NET, C++, Electron, Rust, Tauri, and Flutter projects. Sources: [WinApp CLI on Microsoft Learn](https://learn.microsoft.com/en-us/windows/apps/dev-tools/winapp-cli/), [Announcing winapp](https://blogs.windows.com/windowsdeveloper/2026/01/22/announcing-winapp-the-windows-app-development-cli/)
- **WinGet:** The Windows Package Manager, which lets you install, update, and configure development tools and dependencies directly from the command line. Beyond installs, `winget configure` applies declarative WinGet Configuration files (YAML + PowerShell DSC). Source: [WinGet Configuration](https://learn.microsoft.com/en-us/windows/package-manager/configuration/)
- **Windows Terminal:** A modern, GPU-accelerated terminal application with tabs, panes, Unicode support, and extensive customization for any command-line workflow.
- **Dev Drive:** A storage volume optimized for developer workloads, featuring a performance-tuned file system and Microsoft Defender antivirus integration for faster builds. A ReFS volume; create it in Settings > System > Storage > Advanced storage settings > Disks & volumes. Keep developer tools themselves (Visual Studio, SDKs) on the main drive; put repos and package caches on the Dev Drive.
- **Windows Developer Configurations:** Curated, declarative setups that configure your Windows development environment in one step—installing tools and setting preferences so you can get coding faster. Open-source collection at `microsoft/WindowsDeveloperConfig`, built on a single `.winget` DSC file applied with one command: `winget configure -f .\windows-dev-config\dev-config.winget`. Configs are idempotent (safe to re-run) and cover a full developer workstation, a WSL shell, or a single language toolchain. Source: [WinGet Configuration](https://learn.microsoft.com/en-us/windows/package-manager/configuration/)

## AI assistance and samples

- **GitHub Copilot WinUI 3 Development Plugin:** Enhances your AI coding agent with Windows-specific context, helping you build and modify WinUI apps more intelligently. Distributed through the WinAppCli plugin marketplace, shared by Copilot and Claude Code: `copilot plugin marketplace add microsoft/WinAppCli`, then `copilot plugin install winui@winappcli` (the `winappcli@winappcli` plugin covers the CLI itself). Source: [WinApp CLI on Microsoft Learn](https://learn.microsoft.com/en-us/windows/apps/dev-tools/winapp-cli/)
- **Code Samples (WinUI 3 Gallery, Windows App SDK samples):** A browsable collection of sample apps that demonstrate Windows features, API usage patterns, and end-to-end scenarios to accelerate your learning. Repositories: `microsoft/WinUI-Gallery` (WinUI control demonstrations) and `microsoft/WindowsAppSDK-Samples` (Windows App SDK examples) — both already catalogued in [forai/categories/windows-resources.md](../../../forai/categories/windows-resources.md). `winapp find-ui` searches these samples from the terminal.

## Starter workflow (checked 2026-12-01)

```powershell
# One-command machine setup (Visual Studio + WinUI workload + Developer Mode)
winget configure -f https://aka.ms/winui-config

# Or the terminal-first path: .NET 10 SDK + WinApp CLI
winget install --id Microsoft.DotNet.SDK.10 --exact --source winget
winget install --id Microsoft.WinAppCli --exact --source winget

# Scaffold, run (starts WinUI DevTools for supported projects), inspect
winapp new --name MyApp --template winui-navview --use-defaults
cd MyApp
winapp run .
winapp devtools inspect
```
