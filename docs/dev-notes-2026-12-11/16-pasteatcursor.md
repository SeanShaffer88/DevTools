# PasteAtCursor — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/PasteAtCursor.
State: v1.2.0 pushed to main at `90e3e32`. The .7z removal followed. See file 21.

## What was built in v1.2.0

- Per-destination copy or move.
- Set `"mode": "copy"` or `"mode": "move"` in settings.json.
- A forced mode wins over the clipboard.
- The menu marks folders as "always copy" or "always move".
- A bad mode value falls back to clipboard behaviour.
- A menu keyboard shortcut.
- The `menuShortcut` setting defaults to Ctrl+Alt+V.
- The shortcut opens and closes the menu.
- `"none"` or an empty value turns it off.
- The gesture is parsed in Core.
- A gesture needs at least one modifier.
- Bad text is rejected with a settings warning, never a crash.
- The setting takes effect at the next menu open.
- Undo last paste.
- Each finished paste is recorded in state.json.
- The tray menu offers "Undo paste to …".
- Copies are deleted where they landed.
- Cut items move back through the paste engine.
- The engine never overwrites.
- An item whose old place is taken stays put.
- The summary names that item.
- Undo has one level only.

## New files

- `src/PasteAtCursor/Core/HotkeyGesture.cs`
- `src/PasteAtCursor/Core/UndoEngine.cs`
- `tests/PasteAtCursor.Tests/HotkeyGestureTests.cs`
- `tests/PasteAtCursor.Tests/UndoEngineTests.cs`

## Behaviour note

- A folder can force "copy" while the clipboard holds a cut.
- The clipboard stays untouched after that paste.
- That is correct.
- The items still exist at the source.

## Test trap on this VM

- `dotnet test` fails here.
- The vstest testhost cannot connect.
- Build Release first.
- Copy the xUnit console runner into the test bin folder.
- Run the suite from that folder.
- The app targets net8.0-windows and builds with EnableWindowsTargeting.
- global.json pins SDK 8.0.400.
- Dotnet ran from /tmp with SDK 10.0.100.
- The repo file stays untouched.

## Docs

- Version in Directory.Build.props went 1.1.0 to 1.2.0.
- CHANGELOG.md has the [1.2.0] section in ASD-STE100.
- ROADMAP.md drops finished items, per the file's own rule.
- Tray menu, destination menu, global shortcut, and RegisterHotKey conflict behaviour on a real Windows PC stay Unverified.
