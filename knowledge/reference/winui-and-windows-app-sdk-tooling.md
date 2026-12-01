# WinUI and Windows App SDK tooling

Reference catalog of the tools, frameworks, and Visual Studio features used
to build WinUI 3 and Windows App SDK apps, added 2026-12-01.

Scope note: this is a reference catalog, not an adoption. WinUI 3 remains
banned as a sanctioned stack for this family's own projects (see
[stack-decision-table.md](stack-decision-table.md)); a stack named directly
in a project's brief supersedes that table for that project.

## IDEs

- **Visual Studio (2022+):** The recommended IDE for building WinUI and Windows App SDK apps. It includes built-in XAML Hot Reload, Live Visual Tree, and rich debugging features.
- **Visual Studio Code:** A lightweight alternative that supports WinUI development when combined with the .NET SDK, WinUI project templates, and command-line tools.

## Framework and templates

- **Windows App SDK:** The foundational framework that provides a unified set of APIs and tools for building modern Windows apps with WinUI.
- **WinUI 3 Project Templates (dotnet new):** Open-source project and item templates that let you quickly scaffold new WinUI applications using the dotnet new command.

## Live tooling in Visual Studio

- **XAML Hot Reload:** Automatically pushes XAML changes to your running app without requiring a restart, enabling a fast edit-reload-inspect loop.
- **Live Visual Tree:** Shows the full runtime element tree of your app, allowing you to select and inspect elements directly during debugging.
- **Live Property Explorer:** Displays and lets you edit all properties of a selected element while the app is running, making it easy to test UI changes on the fly.
- **XAML Live Preview:** Renders your running app inside Visual Studio so you can inspect it without switching windows, complementing the Live Visual Tree and Live Property Explorer.

## Inspection

- **DevTools for WinUI (winui-devtools):** A dedicated tool that lets you inspect a running WinUI 3 app's XAML trees, bindings, and dependency properties, and even leave comments on elements for AI agents to turn into code changes.

## Toolkits and libraries

- **Windows Community Toolkit:** A collection of controls, helpers, and extensions for WinUI 2, WinUI 3, and Uno Platform developers that simplifies common developer tasks.
- **DevWinUI:** A comprehensive package that gathers custom controls, styles, landing pages, and compositions in one place to help you experience WinUI 3 quickly and easily.
- **Microsoft.UI.Reactor:** A library where every control you render is a real WinUI control (Button, TextBox, NavigationView, etc.), offering higher-level building blocks like flex layout, charting, and data grids.
- **Uno Community Toolkit:** Provides XAML templated controls, layout controls, and various helper classes as part of the Windows Community Toolkit ecosystem.

## Environment, packaging, and setup

- **Windows App Development CLI (winapp):** A command-line interface for managing Windows SDKs, packaging, app identity, manifests, certificates, and build tools across any app framework.
- **WinGet:** The Windows Package Manager, which lets you install, update, and configure development tools and dependencies directly from the command line.
- **Windows Terminal:** A modern, GPU-accelerated terminal application with tabs, panes, Unicode support, and extensive customization for any command-line workflow.
- **Dev Drive:** A storage volume optimized for developer workloads, featuring a performance-tuned file system and Microsoft Defender antivirus integration for faster builds.
- **Windows Developer Configurations:** Curated, declarative setups that configure your Windows development environment in one step—installing tools and setting preferences so you can get coding faster.

## AI assistance and samples

- **GitHub Copilot WinUI 3 Development Plugin:** Enhances your AI coding agent with Windows-specific context, helping you build and modify WinUI apps more intelligently.
- **Code Samples (WinUI 3 Gallery, Windows App SDK samples):** A browsable collection of sample apps that demonstrate Windows features, API usage patterns, and end-to-end scenarios to accelerate your learning.
