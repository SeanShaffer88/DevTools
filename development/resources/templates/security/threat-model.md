# Threat Model

Assets: source integrity, credentials, user files, dependency provenance and produced artifacts.
Boundaries: input/parser, archive/extraction root, child/host, network/cache, artifact/consumer.

| Threat | Control | Verification |
| --- | --- | --- |
| Path traversal or links | Contained paths, refuse links, exclusive creation | Escape/link fixtures |
| Compromised dependency | Exact upstream/version, reviewed terms and hashes | Identity audit plus separate security review |
| Command injection | Explicit executable and argument array | Adversarial argument fixture |
| Secret leakage | Redacted bounded diagnostics | Review selected owned outputs |
| Orphan process or partial state | Ownership/deadline and atomic commit/rollback | Cancellation/failure exercise |

Record residual risks, owner and review date. Hashes establish identity, not trust; offline input can still be unsafe.
