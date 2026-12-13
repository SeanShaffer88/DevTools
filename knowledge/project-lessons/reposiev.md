# RepoSiev — Project Lessons

RepoSiev is a Python standard-library CLI that reports issues in local Git work trees without changing them.

## 1. A failed Git check is not zero

- **Problem:** A failed status or upstream comparison can look clean if the report keeps default zero counts.
- **Cause:** Git command failure was treated as a valid empty result.
- **Fix:** Set affected counts to `null` and add an explicit issue such as `status_unknown`, `upstream_counts_unknown`, or `unreadable`.
- **Trap:** JSON consumers may interpret zero as a verified clean result.
- **Rule:** Unknown is different from zero. Keep the issue visible in text, JSON, and `--only-issues`.

## 2. Linked worktrees use a `.git` file

- **Problem:** A scanner that expects `.git` to be a directory misses linked worktrees.
- **Cause:** Git stores a pointer file in a linked worktree; the main checkout usually has a `.git` directory.
- **Fix:** Recognize either a `.git` directory or file, then inspect the worktree through read-only Git commands.
- **Trap:** Tests that only use clones never exercise this layout.
- **Rule:** Include a real `git worktree add` fixture in repository-discovery tests.

## 3. Staged and unstaged counts are separate

- **Problem:** One file can have staged edits and additional unstaged edits at the same time.
- **Fix:** Count porcelain status columns independently; document that the same path can contribute to both counts.
- **Rule:** Test a partly staged file plus a second staged file.

## 4. `--only-issues` must preserve uncertainty

- **Problem:** A useful filter can accidentally hide a failed check when no issue count is positive.
- **Fix:** Filter by the issue list, not by non-zero counts. Assert the output and exit code for text and JSON.
- **Rule:** Test failed status, failed comparison, and unreadable-repository results through the actual CLI path.

## 5. Cross-platform tests need real Git fixtures

- **Problem:** Linux-only process and filesystem behavior does not verify Windows behavior.
- **Fix:** Run the standard-library suite on Windows and Linux CI, with Git-created repositories and worktrees.
- **Verification:** This change passed all four Windows/Linux × Python 3.10/3.13 CI jobs.
- **Trap:** A configured matrix is not evidence until every job completes successfully.

## 6. Keep the scanner read-only

- **Problem:** Repository-reporting tools can drift into fetch, stage, commit, or push actions.
- **Fix:** Keep commands observational and run Git with optional locks disabled.
- **Rule:** Report findings; leave repository actions to the developer.
