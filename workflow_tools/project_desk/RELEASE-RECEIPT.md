# Release Receipt pilot

Use a release receipt to check which recorded Windows 11 x64 results apply to the files you staged. The command reads files and prints a report. It does not start Windows, run tests, edit the checkout, or publish a release.

## Record results

1. Prepare a [Windows Proof candidate file](examples/candidate.json). Get the expected full commit SHA from the approved build record, not from the candidate file. Keep the staged directory unchanged while the command reads it.
2. Copy the [example scenario list](examples/receipt-checks.json). Use one entry for each required action. Give clean install, upgrade, and uninstall different IDs. Use the exact candidate artifact path. For an upgrade, also set `baseline_sha256` to the hash of the previous package you intend to test.
3. Run `receipt` with `--format json` before testing. Save the `context_sha256` for each planned scenario. It identifies the exact scenario, candidate commit, package, evidence type, platform, and optional baseline. It is not a digital signature.
4. Copy the [example results](examples/receipt-observations.json). Record the result from the actual Windows test: `pass` or `fail`, the original `context_sha256`, the measured package and optional baseline hashes, the platform and numeric Windows build, and a short evidence ID. Use `kind` of `manual` for an operator check or `script` for a result from a test script. Keep logs and screenshots separate.
5. Run `receipt` again with `--observations`. Read the report. Do not copy a new context hash into an older result to make it match. Repeat the test when the relevant input changes.

To record a skip explicitly, use only `check_id`, `kind`, and `result: "skipped"`. Otherwise leave the result out. Use an evidence ID such as `uninstall-after-reboot-01`, not a path or URL. Each scenario ID can occur only once per list. Use a separate ID for each baseline version.

## Read the report

- **Passed or failed:** The supplied result matches the required scenario and current package. Open the evidence before you rely on the result.
- **Not run:** No applicable test result is recorded, or the check was skipped.
- **Stale:** The reported result does not apply to the current check. For example, the local package or the previous package's recorded hash differs.

Exit 0 means all declared scenarios have matching pass records and all manifest files match their recorded hashes. Exit 1 means a failed, missing, or stale result, or a file or commit mismatch. Exit 2 means invalid input. None of these codes sets a release gate.

Project Desk checks the staged files directly. For test execution, platform, and the previous package hash, it checks the supplied records only. It does not read the referenced evidence, check who wrote the records, verify signatures, or decide if the scenario list is complete. Use the normal release checklist and keep these records with the build they describe. Do not put private logs or test data in the public repo.

## How this differs from Windows Proof

`proof` checks the candidate hashes and can prepare a FieldVerify checklist for the whole manifest. `receipt` uses the same file checks. It adds a result for each declared scenario and shows when a previous result no longer matches. Use `proof` to prepare the general checklist. Use the pilot to test whether individual result tracking helps.

The example uses a text fixture and invented results. It is not release evidence.
