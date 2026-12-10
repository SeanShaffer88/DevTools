# Copy into the target project's root AGENTS.md

## Required writing standard: ASD-STE100

Use ASD-STE100 Simplified Technical English for every item of English technical
prose that this project puts in scope in [docs/STE-SCOPE.md](docs/STE-SCOPE.md).
This includes new or edited prose, generated drafts and text produced by a tool.
Apply this rule throughout this repository, including its subdirectories.
Use the edition identified in the scope file.

- Before writing, read the scope, the authorized current project copy of the
  standard, and [docs/ste-terms.csv](docs/ste-terms.csv).
- Use approved words in their approved meanings and parts of speech. Use
  project technical names and technical verbs only as the pinned requirements
  permit, with the reviewed meanings in the terminology register.
- Preserve the technical meaning, order of operations, preconditions, warnings,
  and exact executable literals. Use consistent names. Do not translate or
  silently change code, file names, command flags, UI labels quoted verbatim,
  protocol names, numeric values, or data schemas.
- If a term is missing or an exact supported label conflicts, flag it for the
  reviewer. Do not invent a term, silently whitelist ordinary prose, or change
  an interface to make a document pass a checker.
- Run the applicable configured check and complete [docs/STE-REVIEW.md](docs/STE-REVIEW.md).
  Checkers do not establish conformance by themselves. If the pinned standard,
  required checker or reviewer is unavailable, report the gap and do not label
  the changed material compliant.
