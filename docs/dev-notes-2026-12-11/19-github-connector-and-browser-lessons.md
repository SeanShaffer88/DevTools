# GitHub connector and browser — developer notes

Date: 2026-12-10 to 2026-12-11.
These lessons cost real time.
Follow them first, not after a failure.

## Workflow files

- The connector cannot write `.github/workflows/*`.
- The write returns 403.
- Workflow files land through the browser upload page only.
- The route is `github.com/<owner>/<repo>/upload/<branch>/<path>`.
- Upload one folder per batch.
- The GitHub web text editor is banned for file landing.
- It once sat 50 minutes on one edit page and never saved.
- A file-landing task with no commit after 15 minutes dies.
- Re-run it through the upload page.

## Push rules

- Connector `push_files` takes plain text.
- Never pass base64.
- Base64 lands in the file as literal text and breaks the build.
- One push call has an argv limit near 128 KB.
- Chunk under 100 KB.
- For large text, use `/opt/hatch/bin/github push-files` with `--source-dir` and a NUL-delimited `--paths-file`.
- Push in few fat batches.
- Never loop per-file writes.
- Snapshot pushes drop the executable bit.
- The connector cannot create repos, branches by delete, tags, or releases.
- Tags and releases go through the browser Releases UI.
- The connector has no release-read tool and no check-runs tool in most paths.
- One path exists: `pull_request_read` method `get_check_runs`.
- Read back after every change.
- After a timeout or an unsure write, inspect the state before a retry.

## Rate limits

- A connector 429 is a hard stop for that provider in that attempt.
- Do not retry, sleep, or route around it in the same attempt.
- Feelprint and PasteAtCursor both stopped partway on a 429.
- The work resumed only after a reset and a named approval.
- The anonymous public API limit is shared.
- It ran out again and again on both days.
- A 403 from that limit is not proof of absence.
- It is proof of no data.
- CI watch cycles failed all morning on that limit.
- A blocked check is not a clean pass.
- Say "unverified" when the limit blocks the read.

## Browser route

- All GitHub browser work uses the cloud browser session.
- Never use the device or in-app browser for sign-in.
- Its GitHub sign-in times out.
- Browser upload grants cap at 64 files per call.
- The upload page flattens a mixed-folder batch.
- Upload folder by folder.
- Grants reject binaries near 100 MB.

## Local git

- Local git has no push credential on this VM.
- Pushes go through the connector or the browser.
- A fresh clone needs the intended Git identity configured before committing.

## Scheduled jobs

- A scheduled job has no chat to message from.
- Its `chat.send_message` call fails.
- The report must ride in the run result.
- Do not promise delivery the job cannot make.
