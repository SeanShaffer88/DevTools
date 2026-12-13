# PartDrop v0.2.0 — developer notes

## Problems

- The extraction code lived in the WPF app project. A test project that references a WPF app cannot run without Windows. Unit tests had no clean target.
- The app targeted .NET 10. The code used no .NET 10-only APIs, so the preview-era target gave no benefit.
- The old smoke test project referenced the app. It carried the same Windows lock.
- The XAML file named the `MediaImage` type without an assembly. The build failed after the type moved to the core library.
- A test entry with 101 MB of zeros and no compression filled temp storage. Large test data needs compression.
- The local VM test host did not connect for `dotnet test`. The xUnit console runner, copied into the test output folder and run from there, worked.
- The GitHub connector cannot write `.github/workflows/*`. It returns 403. Workflow files must land through the GitHub upload page.

## Solutions

- Moved `PptxExtractor` and its records to a new plain .NET 8 library, `PartDrop.Core`. The app, xUnit tests, and smoke tests all reference it.
- Retargeted the app to `net8.0-windows10.0.19041.0`. .NET 8 is a long-term support release.
- Added `;assembly=PartDrop.Core` to the XAML type namespace.
- Added a ZIP expansion guard: a part past 10 MB that expands to more than 100 times its stored size stops the inspection. Both limits are named constants. The guard runs on inspection and again on export reads.
- Skipped media parts whose path holds a parent (`..`) segment.
- Turned on Roslyn analyzers (`latest-recommended`), code style in build, and warnings as errors in the core and test projects. Fixed the core findings in code (static reserved-name set, concrete collection types).
- Test method names keep the `Method_Scenario_Result` pattern. CA1707 is off for the test project only, set in `.editorconfig`.
- Pinned line endings with `.gitattributes` (`eol=lf`) and `.editorconfig`. CI on Windows and local builds then agree on format.

## Traps

- `dotnet format` and multi-line edits: files use LF. An edit tool that expects CRLF fails to match. Check the real line endings before a scripted edit.
- A size test can pass for the wrong reason: a compressed oversized entry trips the expansion guard before the size cap. Both paths throw the same error type. Keep one stored (uncompressed) large-entry case in mind when a test must prove the size cap alone.
- SDK 10 builds .NET 8 targets fine. A green CI run under the old workflow does not prove the SDK pin changed. Read the workflow file, not only the check result.
- vstest on this VM can time out even when the tests are sound. Use the xUnit console runner from the test output folder before you doubt the tests.
