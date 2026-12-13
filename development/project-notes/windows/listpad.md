# ListPad

WPF list manager. Empty-state guards, command guards, and the PAF-only release shape.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/ListPad)

## Developer lessons

- **Scope and evidence:** ListPad v0.1.4, released 2026-12-13. Evidence is source review and CI. Windows runtime is Unverified.
- **Symptom:** the detail pane stayed live with no list selected. The pane bound to a null `SelectedList`. Bindings failed in silence. All detail controls stayed on. Add and Delete also stayed on with no valid target.
- **Cause:** the view model had no selected-list state, and the commands had no `CanExecute` guard. A guard inside the method hid the fault.
- **Fix:** add `HasSelectedList` and `HasLists` to the view model. Notify from `SelectedList` and from the `FilteredLists` collection change event. Add `CanExecute` to commands that act on a selection or on text input. Keep the method guard as a second check. Collapse the detail content when no list is selected and show a plain empty-state text in the pane.
- **Release shape trap:** do not drop an asset from the pack script alone. The release workflow checks and uploads the same asset set. Both files must change in one release. v0.1.4 ships Setup.exe and the `.paf.exe` file only, plus SHA256SUMS.txt. No plain Portable.zip.
- **Workflow trap:** the GitHub connector got 403 on `.github/workflows/*` through both the contents API and the git tree API. Workflow files must land through the upload page.
- **Test trap:** on this VM, the xUnit console runner needs `LD_LIBRARY_PATH` set to the test bin `runtimes/linux-x64/native` folder. Without it, every SQLite test fails with a missing `e_sqlite3` library. The fault is in the test host setup, not in the app.
- **Theme trap:** ToggleButton checked state lives in the theme. Check the theme before you add new state code in a view.
- **Stale tree trap:** a stale local tree can hold an old release shape. Check the live head before any edit.

## v0.2.0 lessons (2026-12-13)

- **Scope and evidence:** ListPad v0.2.0, the in-scope fixes batch. Evidence is the local full gate and Windows CI. Windows runtime is Unverified.
- **Migration trap:** `GetListWithItemsAsync` re-fetched items after tags were attached and silently dropped them. When a loader attaches data in a second pass, no later step may re-fetch and overwrite the first pass.
- **Migration rule that worked:** one transaction per step, with the `user_version` bump inside the same transaction. A step that throws rolls back both its schema change and the version bump. Write a one-time safety copy of the database before the first pending step runs.
- **Checksum rule:** hash the backup snapshot with the checksum field empty, and write the hash into that field. On restore, recompute the same way. Any edit to the file then fails the check before data changes.
- **Export/import symmetry trap:** the Markdown exporter writes priority, due date, and tags after the item text. The importer must strip them in reverse order (tags, due, priority) or the markers land in the item text.
- **WPF trap:** an `async void` helper cannot be awaited. Three export handlers failed the Windows build with "Cannot await 'void'". Helpers that callers await return `Task`. Linux cannot build the WPF project, so this class of fault only shows in Windows CI — read the CI annotations first when the Windows gate fails.
- **Theme rule that worked:** three theme dictionaries with one shared token key set, enforced by a test that compares the key sets and rejects duplicate keys. Views bind tokens with DynamicResource only, so one merged-dictionary swap re-themes the app.
- **Startup rule:** the app creates and shows the main window itself and shuts down with it. No StartupUri, no window before the main window. A staged `run.log` line per startup step names the step that failed when a launch fails.

## v0.2.1 lessons (2026-12-13)

- **Scope and evidence:** ListPad v0.2.1, field fixes from the owner's screenshots of the shipped v0.2.0 build. Evidence is the local full gate, Windows CI, and XAML integrity tests. Windows runtime is Unverified.
- **Fixed dialog height trap:** a fixed `Height` on a dialog window clips the last content row when the field DPI scales text up. The New Category dialog showed no Create button at all, so the feature read as broken, not clipped. Rule: dialogs size to content (`SizeToContent="Height"` with a `MaxHeight` cap), and the action row docks at the window bottom outside any scroll area, so the buttons stay visible in every case.
- **Dialog completeness rule:** a dialog is not done when its fields render. It needs `IsDefault` (Enter confirms), `IsCancel` (Esc cancels), the primary button disabled until its input is valid, and initial focus in the first field. Test all four in the XAML integrity checks.
- **ComboBox template trap:** a WPF style that sets only colours does not retheme a ComboBox. The default template paints the closed box and the popup from system colours and ignores the style `Background`, so themed text (near-white on the dark themes) lands on white and vanishes. Rule: a themed ComboBox needs a full template plus a `ComboBoxItem` style, painted only from theme tokens, with a state test (closed, open, highlighted, selected) per theme.
- **Contrast rule that worked:** selected row on the muted accent brush with the primary text brush passes AA in all three themes (dark, light, high contrast). Check the pair per theme; do not assume one theme's pair proves the others.
- **Guard rule, third time:** a `CanX` property in the view model does nothing until a command names it in `CanExecute` and the selection property carries `NotifyCanExecuteChangedFor`. The template buttons shipped live with no selection in v0.2.0 despite the property existing. The regression test asserts `CanExecute` on the commands, not the property.
- **Enabled-state rule:** a field that depends on a checkbox needs explicit wiring in both directions — set the state at load and on every toggle change — plus a visible disabled style, or the field reads as broken instead of off.

## v0.3.0 — desk redesign stack (2026-12-13)

- **CRLF checksum trap:** a checksum over indented JSON is platform-dependent. The indented writer uses the system line ending, so a hash made on Linux (LF) fails on Windows (CRLF) and the other way round. Rule: normalize line endings before you hash, and accept both forms for old formats that shipped without the rule. Genuine old backups from the Windows app carry the CRLF hash and must keep verifying.
- **Stacked PR workflow rule:** a workflow-file change on the bottom branch of a stack does not reach the upper branches by itself. Push the same change to every branch in the stack, or the upper PRs keep the old workflow. The connector cannot write workflow files; they land through the upload page, then propagate by push.
- **Windows-only compile faults are real:** a missing `using` in a WPF code-behind file passed every Linux check and failed only the Windows build. The Windows CI run is the compile proof for WPF code; a green Linux gate proves Core logic only.
- **Snapshot-push merge trap:** connector pushes make single-parent commits. When the base branch moves in the same file region (here CHANGELOG.md), every stacked PR reports merge conflicts even when the content already holds both changes, because git merges by hunk, not by content. Fix used: move the base branch's conflicting line to a region the stack does not touch, merge the stack in order, then tidy the file on main.
- **Frozen DTO rule, proven again:** backup formats 1 and 2 verify only through DTOs frozen at the old model shape. The v0.3.0 model moved to backup schema 3; old files still verify and restore, proven by fixture files written by the v0.2.1 code.
- **Atomic write rule:** every multi-write change runs on one connection in one transaction. A forced failure in paste, link, and restore tests leaves the data at the last good state.
