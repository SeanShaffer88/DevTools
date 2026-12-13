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
