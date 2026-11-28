# Development Resource Pack

Original MIT templates supplement the canonical domain libraries. Start with
`coverage.json`: all 27 requested resource categories have local entry points,
availability status and remaining gaps. Available means useful local material,
not a complete platform or dependency graph.

Use Python 3.11+ with SQLite support. Run
`python development/tools/resource_coverage.py` from the repository root.
The bounded validator checks local paths, metadata, JSON syntax, locale key parity
and an in-memory SQLite migration/rollback fixture. It does not install tools,
download images, execute bootstraps or certify security/accessibility.

Templates cover environment setup, containers, testing, security, releases, data,
configuration, design, compatibility, localization, accessibility, governance and
maintenance. Replace project-specific fields, review side effects and run actual
target checks before adopting them. Existing third-party resources retain their
own licenses; this original pack uses [MIT](../LICENSE).
