# WidgetWorkbench lessons

Reusable lessons only. Date: 2026-12-13.
The project record lives in ProjectHandbook: `projects/WidgetWorkbench.md`.
That file covers what changed in the project. This file covers method that applies to other projects.

## Check embedded web logic against the Python source of truth

Problem: a single-file HTML editor holds a second copy of the cost and check rules.
The copies drift. The editor gave different memory numbers from the command line.
It also had no check logic at all.

Method:

1. Keep all pure editor logic in one marked block in the template.
   Use start and end comment markers. Keep DOM code outside the block.
2. In tests, extract the block from the built HTML.
3. Run the block under Node with a small driver.
   The driver reads one JSON definition on stdin. It prints cost and check results as JSON.
4. Run the same definitions through the Python code.
5. Compare the full results. Compare numbers, classes, issue codes, messages, and widget labels.
6. Use hard cases in the fixture set: empty set, static widgets, fast updates, Unicode text, custom options, duplicate ids, bad colors, off-grid widgets, and overlap.

Trap: byte counts must match too.
The Python cost method uses the JSON text length for the definition size.
The JavaScript copy must write JSON the same way: same separators, same key order, and the same `\uXXXX` escapes for non-ASCII text.
A compact `JSON.stringify` gives a shorter text. The memory share then differs.

Trap: pair records by position, not by id.
Ids can repeat in a bad set. A lookup by id gives the first match to every record.
Pair by index when the source list and the result list have the same order.

Trap: mirror type rules exactly.
A value check in one copy must match the other copy.
Examples: a whole-number check must reject booleans. A bad update time must give the same cost in both copies. The checker flags the value in both copies.

## Loader shape errors

A loader that calls `.get` on a field must check the field type first.
A bad shape raised an uncaught `AttributeError` and showed a traceback.
Raise a `ValueError` with a clear message instead. Name the widget or its position in the message.
The command line can then print one clean error line.

## v1.2.0 - Windows packaging lessons

Date: 2026-12-13. The project record lives in ProjectHandbook: `projects/WidgetWorkbench.md`, in the v1.2.0 section there. This section covers reusable method only.

### Make binary brand assets with a standard-library generator

Problem: the GitHub connector push route takes UTF-8 text only. Icon, PNG, and BMP files cannot ride it. A browser upload for each binary adds cards and drift risk.

Method: write one small generator that draws the icon and the banner from code and writes every format (ICO, PNG, BMP). Use the Python standard library only (`struct`, `zlib`): PNG is a zlib stream with CRC chunks, BMP is a plain header plus rows, ICO can hold BMP entries. Run the generator as an early CI step. Commit the generator, not the outputs. One drawing feeds the app icon, the installer icon, and the package icons, so the match rule holds by construction.

### Run the shared PAF preflight on the source tree before CI

The shared `check-package.py` in release mode runs on any system. It caught an undocumented launcher key (`ProgramExecutable64`) on this project before the first Windows build. A payload warning is normal at this stage: the payload exe is staged at build time.

### Reuse the last proven project's packaging pattern

This project copied the PartDrop pattern: a thin per-project wrapper that fetches the shared DevTools PAF tools at a pinned commit with size and hash checks, an NSIS script with per-user install, and a tag workflow that guards version agreement across the project file, the changelog, and `appinfo.ini`. Copying a proven pattern cost less than one new design and kept the traps already paid for.

### Prove a freeze spec on the wrong OS first

A PyInstaller spec that builds and runs on Linux proves the entry point and the spec shape. It does not prove the Windows build. The tag workflow still needs its own smoke step that runs the frozen exe on Windows (`--help`, `init`, `validate`, `cost`, `export`, `editor`) before any packaging step.

## End-anchored regexes and Windows checkouts

Date: 2026-12-13. The project record lives in ProjectHandbook: `projects/WidgetWorkbench.md`, in the v1.2.0 CI failure section there. This section covers reusable method only.

Problem: a check reads a text file as one raw string and matches a pattern that ends with `$`. The file in the repo is correct and uses LF endings. A Windows runner checks the file out with CRLF endings. Each line then ends with a carriage return before the newline. The `$` anchor sits after the return, so the pattern never matches. The check reports bad data. The data is fine. The check is wrong.

Method:

1. Verify the stored file before you blame the data. Read the blob back and check its bytes and line endings. A correct blob plus a failing check points at the check or at the checkout, not at the file.
2. Allow an optional carriage return before any end anchor on raw file text: write `\r?$`, not `$`. This applies to any regex on text a Windows checkout may have converted.
3. Pin line endings in `.gitattributes`: `* text=auto eol=lf`, and mark binary formats (`*.ico`, `*.bmp`, `*.exe`) as `binary`. This stops the conversion at the source. Do both steps. Each one alone leaves a gap.
4. Add a regression test. Turn the file text into CRLF in the test and check that the pattern still matches. Check that the old pattern fails on the same text, so the trap stays documented. Read the workflow or script text in a test and check that the pattern in use allows the return.

Note the safe cases, so you do not churn working code: a pattern with no end anchor is safe. A check over split lines is safe, because split lines carry no line endings. Raw-string reads plus multiline patterns are the trap surface.

## NSIS StrFunc uninstaller variants

Date: 2026-12-13. The project record lives in ProjectHandbook: `projects/WidgetWorkbench.md`, in the v1.2.0 NSIS failure section there. This section covers reusable method only.

Problem: NSIS StrFunc builds two forms of each function. The plain form, declared as `${StrRep}`, works only in installer code. Code in Section "Uninstall", and in uninstall functions, must call the uninstaller form. That form puts "Un" inside the brackets, with the same spelling as the declaration: `${UnStrRep}`. The StrFunc documentation example shows Section Uninstall calling `${UnStrStr}` after a `${UnStrStr}` declaration.

Two wrong forms, two build errors:

- A plain-form call in the uninstall section fails the build: `Call must be used with function names starting with "un." in the uninstall section.`
- `${un.StrRep}` is not a command. It fails the build with: `Invalid command: "${un.StrRep}"`. Do not use a dot form. No StrFunc command has one.

An installer that edits PATH in both directions hits this trap by default, because the PATH strip on uninstall is the natural place to reuse the install-side replace call. Correction record: ProjectHandbook, `projects/WidgetWorkbench.md`, section "v1.2.0 NSIS failure, second attempt".

Method:

1. Declare both forms at the top of the script: `${StrRep}` for installer code and `${UnStrRep}` for uninstaller code. Declare the pair for each StrFunc function the script uses in both places, such as StrRep or StrStr.
2. In Section "Uninstall" and in uninstall functions, call only the `Un` form: `${UnStrRep}`. Use the exact declaration spelling.
3. Leave install-section calls in the plain form. Do not change them.
4. Check before you build. List every StrFunc call in the script. Mark the section each call sits in. Each call in the uninstall section must use the `Un` form, and its `Un` declaration must exist.
5. Add a regression test. The test reads the script as text, extracts the uninstall section, and checks three facts: the `Un` declaration exists outside the sections, the section uses the `Un` form, and the section holds neither the bare plain form nor the invalid dot form. Match the bare form with a boundary, because the correct form contains the plain name as a substring. The test runs on any system. It needs no makensis.
