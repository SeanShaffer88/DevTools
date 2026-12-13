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
