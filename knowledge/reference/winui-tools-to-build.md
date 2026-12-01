# 20 WinUI developer tools you can build

Tool ideas for speeding up WinUI development, added 2026-12-01. Each is
framed as a concrete tool with a realistic delivery format and a small MVP.
Companion catalog: [winui-and-windows-app-sdk-tooling.md](winui-and-windows-app-sdk-tooling.md)
(the existing tools these would sit alongside).

## Tool delivery formats to consider

- **WinUI 3 desktop app** — dashboards, previewers, galleries
- **.NET global CLI tool** — scaffolding, linting, packaging, build checks
- **Roslyn analyzer / source generator** — XAML/C# correctness and boilerplate reduction
- **MSBuild task/target** — build-time validation
- **In-app debug NuGet package** — overlays, binding diagnostics, performance HUD
- **Visual Studio extension** — snippets, XAML review, navigation graph
- **CI GitHub Action** — visual regression, accessibility, build doctor

## The 20 tools

| # | Tool | What it does | Build as | MVP |
|---|------|--------------|----------|-----|
| 1 | **XAML Resource Linter** | Detects missing `StaticResource` keys, duplicate keys, unused resources, theme dictionary mistakes | .NET CLI + MSBuild task | Parse `.xaml`/resource dictionaries, build key graph, flag unresolved keys |
| 2 | **Binding Diagnostics Overlay** | Shows binding failures, converter exceptions, and `x:Bind` errors live inside your app | Debug-only NuGet package | Hook `DebugSettings.BindingFailed`, log to an in-app overlay |
| 3 | **Dependency Property Change Logger** | Watch selected DPs and log old/new values, source, and timestamp | In-app debug library | Manual watch list + overlay table |
| 4 | **Hot Reload Companion CLI** | Watches files, rebuilds/restarts app with args, captures screenshot after launch | .NET global tool | `FileSystemWatcher` + `dotnet build` + launch + screenshot |
| 5 | **MVVM Source Generator** | Generates observable properties and commands from attributes | Roslyn source generator | `[ObservableProperty]`, `[RelayCommand]` |
| 6 | **XAML Roslyn Analyzer** | Flags missing `x:DataType`, `async void` handlers, bad `x:Name`, unnecessary `x:Bind` fallbacks | Analyzer + code fix | Detect missing `x:DataType` in `DataTemplate` |
| 7 | **Accessibility Auditor** | Enumerates controls via UI Automation and flags missing names, bad tab order, focus traps | WinUI app + UIA client | Flag controls without `AutomationProperties.Name` |
| 8 | **Visual Regression Screenshot Tool** | Launches app at multiple sizes/themes, captures screenshots, compares against baselines | .NET CLI + CI action | Capture + pixel diff with tolerance |
| 9 | **UI Automation Test Recorder** | Records clicks/keys through UIA and generates C# UIA test code | WinUI app + UIA client | Record element selectors and actions |
| 10 | **MSIX Packaging & Identity Wizard** | Generates/validates manifest, identity, capabilities, certificates; signs packages | WinUI app or CLI | Generate manifest from csproj and validate |
| 11 | **Navigation Graph Visualizer** | Parses `Frame.Navigate` calls and Page types, renders a navigation graph | CLI + WinUI viewer | Static parse of `Navigate(typeof(...))` |
| 12 | **Design Token Extractor** | Converts JSON/Figma tokens into WinUI `ResourceDictionary` colors, brushes, spacing, typography | .NET CLI | JSON → `ResourceDictionary` generator |
| 13 | **Adaptive Layout Previewer** | Hosts a Page in a Frame and previews it at breakpoints/visual states | WinUI app | Resize host and list active visual states |
| 14 | **Performance HUD** | Overlay for FPS, frame time, memory, UI-thread stalls | Debug NuGet package | `CompositionTarget.Rendering` + GC counters |
| 15 | **Mock Data Generator for `x:Bind`** | Reads `x:DataType` and generates design-time sample data | Source generator or CLI | Generate sample instances from simple types |
| 16 | **Control Gallery & Snippet Explorer** | Searchable XAML snippets with live preview | WinUI app | Embed snippets, render via `XamlReader` |
| 17 | **Icon & Font Asset Pipeline** | SVG → PNG scale assets, FontIcon glyph map, csproj updates | .NET CLI | SVG conversion + scale folders |
| 18 | **Crash & Binding Error Dashboard** | Collects local diagnostics and displays recent failures/navigation context | In-app package + viewer | Log binding failures, exceptions, navigation history |
| 19 | **WinUI Build Doctor** | Checks Windows App SDK version, TFM, packaged/unpackaged config, NuGet conflicts | .NET CLI + MSBuild target | Parse csproj/packages and emit fix suggestions |
| 20 | **XAML Diff & Review Tool** | Compares XAML before/after and highlights visual tree/resource changes | CLI or VS extension | Canonical XML diff + resource key diff |

## Best first tools to build

Highest ROI with the least complexity:

1. **XAML Resource Linter** — catches real bugs early and is easy to distribute as a CLI/MSBuild task.
2. **Binding Diagnostics Overlay** — very useful during development; a debug-only NuGet package is enough.
3. **MVVM Source Generator** — removes repetitive boilerplate and is reusable across projects.
4. **WinUI Build Doctor** — saves time on SDK/packaging/NuGet issues.

## Practical architecture tip

Build the core logic as a **plain .NET library** first—XAML parsing, resource graph, manifest validation, screenshot diffing—then wrap it as a CLI, MSBuild task, NuGet package, or WinUI dashboard. That lets the same tool work in Visual Studio, CI, and an in-app debug experience.

## Check before building (added on cataloguing, 2026-12-01)

Some of these already exist in whole or in part — check the catalogued
tooling before building from scratch:

- **#5 MVVM Source Generator** — `CommunityToolkit.Mvvm` already ships
  exactly this: `[ObservableProperty]` and `[RelayCommand]` source
  generators, and the `winui-mvvm` template wires it in. Build this only
  if you need behavior the toolkit does not offer.
- **#10 MSIX Packaging & Identity Wizard** and **#19 WinUI Build Doctor** —
  the `winapp` CLI already covers slices of both (`winapp init`,
  `winapp pack`, `winapp az-sign`, SDK/runtime setup checks). Scope these
  to the gaps winapp leaves, or build them as a friendlier front end over it.
- **#2 / #18 Binding diagnostics** — WinUI DevTools (in WinApp CLI 0.8)
  already inspects bindings and dependency properties on a running app;
  the in-app overlay/dashboard versions still add value where DevTools
  cannot attach (CI, packaged builds, end-user machines).
- **#7 Accessibility Auditor** — Accessibility Insights for Windows
  already does UIA-based live inspection; an auditor tailored to
  build-time/CI checks is the open space.
