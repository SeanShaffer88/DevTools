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

## Beyond Templates

Actual consumable [native/Lua source kits](../samples/native-dependencies/README.md),
[original media](../starter-assets/README.md), an
[accessible local web example](../examples/accessible-web/README.md), and a
[real minimal OCI image](../container-images/README.md) supplement this template
pack. [Pinned upstream sources](../vendor/README.md) keep their own licenses,
versions and dependency limits. Successful fixture checks are specific to the
recorded target and do not turn partial SDKs into complete offline toolchains.

## Translation workflow

The [translation pack](../translation/README.md) adds original briefs, glossary,
segments, TMX/XLIFF/PO/SRT examples and a bounded offline CSV QA tool. Use the
workflow for context, source freeze and human review. Format examples do not
validate standards conformance or prove linguistic quality.
