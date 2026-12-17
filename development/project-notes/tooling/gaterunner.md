# GateRunner

Trusted, explicit local quality gates.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/GateRunner)

## Developer lessons

- **Green but wrong scope:** a filtered test gate missed a golden-fixture failure; in GUI crates lib-only tests can skip binary tests. State test targets per project; if a feature is gated, exercise the feature explicitly. Record skipped commands and outputs separately.
- **Set up before validation:** run dependency resolution first only when the engine needs it (for example Flutter package resolution before format checks). Review the command manifest, use the dry-run plan, and do not assume the runner is an execution sandbox.
