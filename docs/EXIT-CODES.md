# Exit codes

Three conventions exist in this repo. They are named once here and used consistently:

- **Legacy helpers** — the original toolkit wave. They keep their original codes.
- **Runtime-wave helpers** — the newer runtime, dependency, execution and quality tools.
  They add `3` for "required evidence is unavailable or unknown".
- **Python tools** — the `ai_tools` dispatcher and the `workflow_tools` CLIs.
  New utilities use `0`/`1`/`2`; older Python utilities preserve their published
  legacy codes (see the Python section below).

## Legacy helpers

| Code | Meaning |
| --- | --- |
| The child's own native code | `Invoke-DevBuild.ps1` only: a failed command's exit code is passed through unchanged |
| `0` | Verified success |
| `2` | The command succeeded, but a requested artifact is missing or unreadable (for `Invoke-DevBuild.ps1`); for other legacy helpers, a definite check failure |
| `124` | `Invoke-DevBuild.ps1 -TimeoutSeconds` only: timeout, `TimedOut` status, partial logs, artifact verification skipped |
| `125` | Setup, start, or evidence failure — the check itself could not run |

`Invoke-DevBuild.ps1` in one table:

| Situation | Exit code |
| --- | --- |
| Command succeeded and every requested artifact was read and hashed | `0` |
| Command succeeded but a requested artifact is missing or unreadable | `2` |
| Command failed | The command's native exit code |
| Timeout (`-TimeoutSeconds`) | `124` |
| Setup, start, or evidence failure | `125` |

Because a child can itself exit `2` or `125`, inspect `result.json` to distinguish a
child exit from a runner failure. Each run contains `stdout.log`, `stderr.log`, and
`result.json` with `schemaVersion: 1`, UTC timestamps, the resolved executable, process
and runner exit codes, artifact sizes and SHA256 hashes. No artifacts requested means
process success only. Hashes establish file identity, not correctness or freshness.

## Runtime-wave helpers

| Code | Meaning |
| --- | --- |
| `0` | Applicable checks pass |
| `2` | A definite mismatch or failure — or, for build comparison, observed differences |
| `3` | Required evidence is unavailable or unknown; no verdict is claimed |
| `125` | Malformed input or setup failure |

A passing fixture test whose expected result is Unknown is not host or runtime
certification.

## Python tools (`ai_tools`, `workflow_tools`)

New agent-facing Python utilities use:

| Code | Meaning |
| --- | --- |
| `0` | Pass — warnings may still be present in the report |
| `1` | Invalid input, runtime, or IO error — the check itself could not run |
| `2` | Error-severity finding, or a policy/drift failure |

Older Python utilities preserve their published exit codes for compatibility:
commonly `0`/`2`/`125`, with some commands also using `3` for unknown or
not-performed and `124` for timeout. Read the individual command guide before
automating a legacy Python command; for legacy setup failures the JSON error
object may be written to stderr, so inspect both output streams and always
check the process exit code. The machine-readable command index is
`ai_tools/manifest.json`; the shared report envelope is
`schemas/agent-tool-result-v1.schema.json`.
