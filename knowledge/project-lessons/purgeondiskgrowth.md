# PurgeonDiskGrowth lessons: reusable checks for snapshot-diff tools

Project record: ProjectHandbook, `projects/PurgeonDiskGrowth.md`. This page keeps only reusable lessons.

## Lessons

- Ship the example data files that the docs name. A test must load the shipped examples and run the documented command on them. Docs that name missing files pass review and fail the user.
- In a folder-size snapshot, a direct-child test is a name test. A name with a path separator is a nested path, never a direct child. Test fixtures for direct children must use names with no separator.
- Escape every user-controlled string in generated HTML reports. Folder names are user data. Test with a name that holds `<`, `>`, `&`, and a quote.
- An incomplete scan must poison every output form. Text, JSON, and HTML must all refuse to rank growth. Test each form, not only one.
- A threshold of 0 must not report equal sizes as growth. Use `max(1, threshold)` for the growth test and test the equal-size case.
- Write snapshot files atomically: temp file in the same folder, then replace. Reject output paths inside the scanned folder. Both rules stop a scan from changing its own measurement.
- Skip links during a size scan. On Windows, also skip directory reparse points. `os.stat` with `follow_symlinks=False` plus `st_file_attributes` covers both. Test junctions on Windows in CI, because the local Linux gate skips that test.

## Reusable check

Run this check on any snapshot-diff tool before release:

1. Scan a fixture tree. Grow one folder. Scan again. The compare report must name that folder with the right delta.
2. Scan the same tree twice. Compare must report no growth at threshold 0.
3. Make one folder unreadable. The scan must mark itself incomplete. Compare must refuse to rank growth in text, JSON, and HTML.
4. Add a folder link that points outside the tree. Totals must not change.
5. Run the documented example command on the shipped example files. It must work with no edits.
