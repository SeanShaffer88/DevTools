# Project Desk

Check a release, run the CtxDrop test suite, or get a short summary of a Git checkout. Project Desk does not merge, tag, publish, start a VM, or run an installer.

## Features

- Collect GitHub check results only when you request them. Keep the exact commits and workflow attempts with the results.
- Review results offline. Keep missing Windows tests separate from passed CI checks.
- Check the SHA-256 of local release files and make a manual FieldVerify checklist.
- Use the Release Receipt pilot to match reported Windows results to a build and specific checks.
- Read the branch, commit, and change counts of one checkout without a fetch or file change.
- Run the CtxDrop tests with GateRunner. Keep the full log on disk and get a short report for the exact commit.

## Demo

The [sample release report](examples/sample-release-report.md) keeps the release on hold even though its automated test passed.

## Screenshots

No screenshots. Project Desk is a command-line tool.

<details>
<summary>Installation</summary>

Use Python 3.11 or later. Keep this folder with the DevTools checkout. No Python packages are required. Use Git for Project Resume and the CtxDrop recipe. For the recipe, keep the GateRunner folder next to Project Desk. To run the tests, use Windows and the .NET SDK that CtxDrop specifies. GitHub CLI is optional.

```powershell
python .\workflow_tools\project_desk\project_desk.py --help
```

</details>

<details>
<summary>Usage</summary>

From the DevTools root:

```powershell
$desk = '.\workflow_tools\project_desk'
python "$desk\project_desk.py" release "$desk\examples\snapshot.json"
python "$desk\project_desk.py" resume --repo . --commits 3
python "$desk\project_desk.py" proof "$desk\examples\candidate.json" --expected-sha ('a' * 40) --artifact-dir "$desk\examples"
```

The sample release report exits with code 1 because the Windows test is not recorded. The sample artifact is a text file, not an installer.

Run the Release Receipt example:

```powershell
python "$desk\project_desk.py" receipt "$desk\examples\candidate.json" `
    --expected-sha ('a' * 40) --artifact-dir "$desk\examples" `
    --checks "$desk\examples\receipt-checks.json" `
    --observations "$desk\examples\receipt-observations.json"
```

The example reports one passed, one failed, and one missing result. See the [Release Receipt guide](RELEASE-RECEIPT.md) to record your own results.

For CtxDrop, use a clean worktree at a commit you reviewed. Copy the full commit SHA from the reviewed PR. Use a new log file outside the worktree.

```powershell
$ctxDrop = 'C:\path\to\CtxDrop'
$commit = '<full reviewed commit SHA>'
$log = Join-Path $env:TEMP ('ctxdrop-check-' + [guid]::NewGuid() + '.log')

python "$desk\project_desk.py" ctxdrop-check --repo $ctxDrop --expected-sha $commit --dry-run
python "$desk\project_desk.py" ctxdrop-check --repo $ctxDrop --expected-sha $commit --log $log
```

The dry run reads Git and prints the plan. It does not run .NET or write a log. A test run can restore .NET packages and write build files. It prints a JSON result with the commit and the status of each step. Keep the full log local. Share only the result and the lines you need to explain a failure. Install, upgrade, Restore, and uninstall still need separate Windows 11 checks.

</details>

<details>
<summary>Configuration</summary>

- **Release plan:** Copy `examples/release-plan.json`. Set the repository, pull request, full head and base commits, and exact job names. Keep private project plans outside this public repo. `base_ref` defaults to `main`.
- **Candidate file:** Copy `examples/candidate.json`. Use the actual artifact checksums, paths relative to the artifact directory, and the released versions to test for upgrades. Obtain `--expected-sha` separately.
- **Handoff:** Give `resume --handoff` a small JSON file with `last_verification` and `next_step`. Treat these notes as input; Project Desk does not verify them. The upstream counts come from the local cache. Project Resume does not fetch or inspect submodule worktrees.

</details>

<details>
<summary>API / Commands</summary>

| Command | Reads or writes |
| --- | --- |
| `github-snapshot PLAN` | Reads GitHub with GET requests. Prints a JSON snapshot. Use `--gh-auth` only when you want to use your existing GitHub CLI login. It does not ask for or store credentials. |
| `release SNAPSHOT` | Reads a local snapshot. Use `--format json` for structured output. |
| `proof CANDIDATE --expected-sha SHA --artifact-dir DIR` | Reads the manifest and files. Optional `--checklist-out PATH` creates a new manual checklist for [FieldVerify](../fieldverify/README.md). It cannot overwrite a file. Optional `--field-results PATH` reads the results for that checklist. |
| `receipt CANDIDATE --checks CHECKS --expected-sha SHA --artifact-dir DIR` | Reads scenario definitions and optional `--observations`. Use `--format json` to see each scenario identifier and package hash. |
| `resume --repo DIR` | Reads the selected Git checkout. Use `--commits 0` to omit commit history. |
| `ctxdrop-check --repo DIR --expected-sha SHA` | Add `--dry-run` to see the plan or `--log PATH` to run the tests on Windows. It stops after a required step fails. It does not run an installer or start a VM. |

For a current plan with real pins:

```powershell
python "$desk\project_desk.py" github-snapshot .\release-plan.local.json > .\release-snapshot.local.json
python "$desk\project_desk.py" release .\release-snapshot.local.json
```

A report does not authorize publication. Exit code 0 means the selected command found no failing requirement in the evidence it used. The proof command can return 0 for matching hashes with manual checks still open. Code 1 means the evidence has a blocker, is incomplete, or did not match. Code 2 means the input or command is invalid.

</details>

## FAQ

**Q: Does a green GitHub job prove a Windows install worked?**  
A: No. Record the result of the actual test separately. FieldVerify records the operator's answers; a report does not establish the machine or the result on its own.

**Q: Can Project Desk run or publish a release?**  
A: No. Use [GateRunner](../gaterunner/README.md) for other reviewed local checks and [PublishPilot](https://github.com/SeanShaffer88/PublishPilot) to check release files. Follow the project's approval and release instructions.

<details>
<summary>Contributing</summary>

Use synthetic data in tests. Do not add credentials, private paths, live logs, or binaries. Run the tests from this directory:

```powershell
python -m unittest discover -v
```

</details>

## License

See the [DevTools license](../../LICENSE).
