# ASD-STE100 project scope

Complete this file before making ASD-STE100 a release requirement. The root
`AGENTS.md` points here. This file applies only to this project.

| Decision | Project value |
| --- | --- |
| Required ASD-STE100 issue and date | Fill in from the authoritative project requirement |
| Authorized copy and access route | Fill in privately; no credentials or redistributable copy here |
| Review owner and release gate | Fill in |
| Approved text checker and pinned version, if required | Fill in, or record human review only |
| Terminology register and approver | `docs/ste-terms.csv`; fill in approver |

Default in scope: authored English technical instructions across the project,
including README, manuals, technical documentation, and help text. Explicitly
include UI text, user-facing diagnostics, comments, and plain-English release
notes when the project rule covers those surfaces. List exact paths or extraction
commands for each. For non-English locales, record separate policy.

| Surface | In scope? | Paths or extraction command | Owner |
| --- | --- | --- | --- |
| README, manuals and technical documentation | Yes | Fill in | Fill in |
| UI labels, tooltips and CLI help | Decide | Fill in | Fill in |
| User-facing errors and warnings | Decide | Fill in | Fill in |
| Release notes and prose comments | Decide | Fill in | Fill in |
| Localized or generated prose | Decide per language/source | Fill in | Fill in |

Exclusions must be narrow and documented. Typical non-prose exclusions: code,
identifiers, full command strings, data examples, paths, exact UI terms the prose
quotes, vendored text, and immutable legal or quoted material. If an upstream
generator supplies in-scope prose, fix its authored source or record a
reviewed exception instead of making manual edits to generated output.
