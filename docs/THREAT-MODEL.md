# Threat model and trust boundaries

Every trust and safety warning in this repo, in one place. The helpers are local
developer tools that run with **your** rights, on **your** machine. Nothing here is a
sandbox, and nothing here phones home.

## Trust boundaries

| Boundary | What crosses it | Rule |
| --- | --- | --- |
| Caller → helper | Paths, arguments, configuration | Helpers validate and bound what they read; they refuse traversal, reparse-point escapes, UNC/device paths and alternate data streams where the shared module is used |
| Helper → child process | Explicit commands you name | **This runner is not a sandbox.** `Invoke-DevBuild.ps1` inherits the caller's environment and access. Do not pass untrusted commands |
| Helper → inspected file | DLLs, APKs, addons, packages | Inspection helpers read bounded structures **without loading or executing** the target. Arbitrary untrusted DLL parsing is outside `Compare-ManagedApi.ps1`'s contract |
| Helper → trusted-owned code | DLL contract calls, fuzz targets, gameplay adapters, migrations | These **do** execute code, in a child process — and **a subprocess is not a security sandbox**. Only run them on code you own and trust, with the explicit acknowledgement switches below |
| Helper → your files and device | Logs, dumps, device output | **Child output and file paths may contain sensitive information.** Logs stay local; review before sharing |
| Helper → network | Nothing by default | The one exception is `Get-DependencyAudit.ps1`'s explicit online mode, which queries configured sources with `--no-restore`. No helper installs packages, signs artifacts, creates releases or tags, changes global settings, or supplies credentials |

## Safe by default vs requires explicit acknowledgement

| Behaviour | Default |
| --- | --- |
| Read-only inspection (environment, project, DLL, package, addon checks) | Safe by default — no writes, no execution of inspected files |
| Running a build or command | Requires you to name the executable explicitly (`Invoke-DevBuild.ps1`) |
| Executing a DLL's primitive functions | Requires `-ExecuteTrusted` plus a declared primitive signature contract (`Test-DllContract.ps1`) |
| UI actions on a window | Requires an owned process plus `-AllowActions` (`Test-WindowsUi.ps1`) |
| Fuzzing a target | Requires an acknowledged trusted target (`Invoke-ParserFuzz.ps1`) |
| Reading managed metadata | Requires `-TrustMetadata` (`Compare-ManagedApi.ps1`) |
| Device operations | Require an explicit serial and finite commands/timeouts; no install, uninstall, or log clearing |
| Online dependency audit | Explicit opt-in only |
| Installer testing | Generation only — you review and run the generated lab yourself in a disposable Windows Sandbox |

## Data handling and redaction

- Result envelopes from the shared module (`lib/DevToolsCommon.psm1`, see
  `lib/DevToolsCommon.md` §7) pass messages, paths and error text through
  `Protect-DtText` before storage. It redacts PEM private keys, GitHub / Slack /
  `sk-…` / AWS tokens, JWTs, `Bearer`/`Basic` credentials, URL credentials, and
  `password` / `secret` / `token` / `api_key` / `client_secret` / `access_key`
  key-value pairs, and replaces the user-profile path with `%USERPROFILE%`.
  The patterns are bounded and run with a timeout, so crafted input cannot cause
  catastrophic backtracking.
- `Find-PrivateData.ps1` reports **redacted candidates only**, within the bounded
  path you select. **Do not expand it into home or authentication directories.**
- Redaction is best-effort pattern matching. It cannot prove text is secret-free.
- **Text redaction cannot promise to sanitize binary dumps.** Crash bundles
  (`Export-CrashDiagnostics.ps1`) may include private application memory; treat a
  dump as sensitive in full, not as redacted text. Screenshots have the same problem.
- Device logs, build logs and run evidence are retained locally by design. Review
  before sharing; prune old run evidence with `tools/prune-runs.ps1` (see the README).

## Out of scope

- Sandboxing or safely executing untrusted code, commands, DLLs or addons.
- Certifying ABI compatibility, installer behaviour, accessibility, signature trust,
  or legal redistribution rights — the helpers report bounded evidence, and say
  `NotPerformed` / Unknown where a check was not done.
- Credential storage or supply of any kind.

Vulnerability reporting: see [`SECURITY.md`](../SECURITY.md).
