# CtxDrop — open item batch (2026-12-16)

## Problem
A sweep listed four open issues in CtxDrop. The repo had zero open issues. The four items were pull requests: #111, #113, #114, and #115. Three were drafts. Always check the item type before you plan the work.

## What happened
- PR #113 (process deadline while reading pipes) was ready in substance. Its Windows checks passed on the exact head. It merged clean. Main head after the merge: 6bbde4cb.
- PR #111 (Drop Gate branding) was fully superseded. Every code file, test, icon, and image matched main byte for byte. Main's README and CHANGELOG held newer text. Its one red check, the layout proof, ran on the stale branch with the old Settings layout. Main has the new Settings layout from PR #123.
- PR #114 (CrimsonInstall 0.17.0 setup build) was superseded. The pin and the patch files were already on main. Main's release flow had moved to an MSI build. A merge would have reverted that flow.
- PR #115 (standard README layout) was superseded. Main's README already used the layout: banner, one visible screenshot, a More screenshots gallery, and folded sections. Main's text was newer. A merge would have restored old beta text.

## Traps
- A stale branch can show a red check that says nothing about main. Check the same job's state on main before you treat the red check as a defect.
- A green old pull request can still be wrong to merge. Diff each file against current main. If main holds the same or newer content, close the pull request as superseded.
- GitHub's branch update button fails when the merge itself conflicts. It does not tell you which side is newer. File-by-file diffs against main give the answer.

## Verified
- PR #113 merged. Its CI checks passed before the merge.
- File hashes for PR #111 assets matched main on both refs.
- File diffs for PR #114 and PR #115 against main, read in full.

## Unverified
- Windows runtime behavior of the merged #113 fix on a real machine. CI passed. No field test ran.
- No release was tagged. CtxDrop 1.0 is still in qualification, so a code-only fix does not start a release.
