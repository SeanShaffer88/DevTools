# Independent review: verification checks for the December 11 handoff

The linked project notes record work at the time it was pushed. A push does not prove that a release exists, that its code passed on Windows, or that it is safe to run on original files. Use the checks below before calling a later revision verified. Start with disposable inputs.

| Project | Before normal use |
| --- | --- |
| PhotoTriage | Verify that report output refuses an existing path, including the path to an original photo. Use fixture names that Windows accepts. |
| PurgeonDiskGrowth | Keep snapshots outside the scanned tree. Verify that the scan skips junctions and reports incomplete scans. Compare identical scans at a zero threshold and check that the report identifies the changed folder rather than just the total. |
| RepoSiev | Find Git through the Windows environment, check that tests ran without unexpected skips, and verify staged and unstaged status separately. |
| TieredAssetOptimizer | Do not qualify an output that exceeds a cap, even if the tool flags it. Check source hashes before and after a run if claiming the input was unchanged. |
| InstallerDetect | Treat extensions and shared signatures as clues. Inspect the file structure separately before assigning a high-confidence label; never run a file to identify its type. |
| CoilKart | Keep a headless result separate from Android input and performance checks. Isolate test saves and verify the branch and working files before syncing. |
| Dustwing | Test the full load-then-save cycle with a disposable unreadable or newer save. Refuse writes to that file, or preserve a verified copy before an explicit reset. Do not infer behavior of a shipped APK from source alone. |

## Reusable rules

- Verify remote access and local changes independently. A 404 and an empty search result do not prove deletion. Check identity, permissions, and repository name before acting. Do not use an ambiguous result to justify deleting a checkout.
- Assign responsibility for creating the tag and uploading artifacts. Verify the tag target, artifact names, and hashes. Do not delete a release page or replace an existing asset just to retry a job.
- Keep account details, nonpublic findings, and machine paths out of public guidance. Scope test results and tool limits to the environment where they were observed.
