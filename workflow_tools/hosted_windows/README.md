# Hosted Windows project tests

Use GitHub Actions to test an exact project commit without using a developer's
computer. The first recipe runs the CtxDrop test project on an x64 Windows
Server runner. It does not run an installer or test Windows 11.

## Run the CtxDrop recipe

1. Find the full commit SHA in the CtxDrop repository.
2. In DevTools, open **Actions > Hosted Windows project tests > Run workflow**.
3. Set **recipe** to `ctxdrop`. Set **revision** to that full commit SHA.
4. When the job finishes, open **Artifacts > ctxdrop-hosted-windows-N**, where
   **N** is the run attempt. Open `evidence.json` for the result and counts.
   Open `ctxdrop.trx` for the test details when the .NET test runner wrote it.

A result of `not-run` means the workflow could not start the test. Check the
job log for the failed step. No installer or Windows 11 desktop check is
included in these results.

A project can also call the shared workflow. Use the full reviewed DevTools
commit SHA in place of the placeholder; use a full commit from CtxDrop for
`revision`. The workflow uses no caller-provided scripts or secrets.

```yaml
permissions:
  contents: read

jobs:
  hosted-tests:
    uses: SeanShaffer88/DevTools/.github/workflows/windows-project-tests.yml@<REVIEWED-DEVTOOLS-COMMIT>
    with:
      recipe: ctxdrop
      revision: ${{ github.sha }}
```

Use that example in CtxDrop when the triggering SHA belongs to the official
CtxDrop repository. In a fork or a workflow in another repository, pass a
reviewed CtxDrop commit instead. The workflow runs only on GitHub-hosted
`windows-2025`. It does not select a self-hosted runner.

Use only public source and synthetic test data in this job. Test logs and
artifacts in a public repository can be accessible to others. Do not add
personal files, credentials, or logs from a real user profile.

## Separate Windows 11 x64 release proof

Use the [CtxDrop native checklist](ctxdrop-native.json) in an isolated,
licensed Windows 11 x64 VM with an interactive desktop. Test only the exact
staged Setup tied to the reviewed release run. Use a clean snapshot or a fresh
guest for each baseline. Use synthetic files and do not expose host
directories, credentials, or unrelated networks. If possible, verify the
artifact before transfer and conduct the guest checks offline.

Use [FieldVerify](../fieldverify/README.md) on a test workstation or the guest
to record the checklist, with a new output folder:

```powershell
py -3 .\workflow_tools\fieldverify\fieldverify.py run .\workflow_tools\hosted_windows\ctxdrop-native.json --out "$env:TEMP\ctxdrop-proof-new" --interactive
```

Review each check before answering. This checklist records operator findings.
It does not launch the VM, run Setup, or validate answers. Record the source
commit, stage run, exact Setup SHA-256, predecessor SHA-256 hashes, Windows
build, and actual observations alongside the report. If using the
[Project Desk draft](https://github.com/SeanShaffer88/DevTools/pull/92),
its Windows Proof tool can check candidate hashes and generate a project
checklist before the operator starts. Keep private results in the approved
evidence location; do not upload them to the public hosted test workflow.

An optional future remote runner must be disposable and restricted to
approved jobs from a private control repository. Do not register a personal
PC, use the remote runner for public pull requests, or let hosted test
success satisfy the native release check. Keep unattended runs separate from
tests that require an interactive session. Nothing in this workflow creates,
registers, or leases a VM.
