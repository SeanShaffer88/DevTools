# Offline package consumers

This original MIT sample consumes the exact Windows x64 package graph in
[`../../acquisitions/package-graphs.json`](../../acquisitions/package-graphs.json).
It builds strict TypeScript, runs the emitted JavaScript, validates local JSON
Schema 2020-12 data with Ajv, and runs pytest against a small cart calculation.
Intentional TypeScript and pytest errors must fail with their expected diagnostics.

From the repository root, using Windows PowerShell 7 and an existing parent:

```powershell
Get-Help ./development/samples/Build-PackageConsumers.ps1 -Full
pwsh -NoProfile -File ./development/samples/Build-PackageConsumers.ps1 -WorkRoot C:/Temp/NewPackageConsumerRun
```

Preparation checks saved archive and notice identities, then copies the reviewed
inputs to a **new** owned directory. It reuses the existing runtime preparer,
which also unpacks unused Zig/Lua tools and native reference sources. No acquired
tool executes during this sample's preparation. All npm/compiler/runtime/pytest
commands execute within the existing zero-capability Windows AppContainer, using
only its owned directories. The harness starts an empty npm cache, seeds it from
saved tarballs, and runs `npm ci --offline --ignore-scripts --no-audit --no-fund`.
It records a portable lockfile and the emitted JavaScript. No user/global package
cache, configuration, registry, package hook, or installed compiler is needed.

Python's saved embeddable distribution has no pip. Pure-Python wheels are unpacked
into an app-private dependency folder; an original bootstrap adds only that folder
and this project's source folder to the embedded interpreter's normal standard
library paths. This follows the embedded application's dependency-vendoring model,
and does **not** claim ordinary pip management of the embedded runtime. The bootstrap
checks actual distribution metadata, versions, active dependency markers, and
version constraints before pytest starts. It disables third-party plugin autoload
and bytecode/cache writes.

`outputs/verification.json` retains actual exit codes, artifact identities and
assertion counts. `results/offline.json` separately establishes the AppContainer's
zero network capabilities and owned-process cleanup. Logs remain in the owned
build root; a retained failed run is diagnostic evidence, not a passing result.

These are small Windows x64 fixtures, not arbitrary-project dependency caches,
full upstream test suites, security certification, or complete JSON Schema
conformance evidence. TypeScript's other platform-specific compiler archives are
not saved. Schemas use only bundled/local definitions; no loader fetches remote
references. The source and retained upstream licenses remain separately scoped.

Implementation references:

- [npm ci and lockfile behavior](https://docs.npmjs.com/cli/v11/commands/npm-ci/)
- [Python embedded-distribution dependency guidance](https://docs.python.org/3/using/windows.html#the-embeddable-package)
- [pytest invocation and plugin control](https://docs.pytest.org/en/stable/how-to/usage.html)
- [Ajv JSON Schema 2020-12 entry point](https://ajv.js.org/json-schema.html#draft-2020-12)
