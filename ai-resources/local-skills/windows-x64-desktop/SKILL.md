---
name: windows-x64-desktop
description: Build, test, and package Windows 11 x64 desktop applications (WinUI 3, WPF, .NET 8+, C++/WinRT) using DevTools safety and quality rules. Drops ARM64.
---

# Windows 11 x64 Desktop Engineering

## Platform Contract
- Target **Windows 11 x64** (`win-x64`, `x64`, `AMD64`). Do **not** add ARM64 build targets, matrices, or publish profiles.
- Prefer PowerShell 7 (`pwsh`) and built-in .NET/Win32 APIs for local scripts.
- Never hardcode secrets, tokens, or connection strings; read from environment variables or Windows Credential Manager.

## Workflow
1. Read DevTools `knowledge/manifest.json` (or `knowledge/ai-bundle.md`) and `windevkit/docs/CATALOG.md` before choosing UI/packaging patterns.
2. Build explicitly with `dotnet build -c Release -r win-x64` or CMake `-A x64` (MSVC x64).
3. Verify UI and runtime hygiene:
   - Per-monitor DPI awareness (`PerMonitorV2`), light/dark theme fidelity, and keyboard focus order.
   - Use DevTools root helpers (`Test-WindowsUi.ps1` with owned process, `Compare-ManagedApi.ps1 -TrustMetadata`, `Find-PrivateData.ps1`) only on bounded project paths.
4. Package cleanly as MSIX, self-contained `win-x64` ZIP, or PortableApps.com package (`portableapps/ai-bundle.md`).
5. Never auto-elevate, modify global Windows registry outside explicit installer scope, or sign artifacts without user authorization.
