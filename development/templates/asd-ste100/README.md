# ASD-STE100 project kit

Use this kit when **one project** requires ASD-STE100 Simplified Technical English
(STE). Installing the kit does not change the rules of DevTools, other
repositories, or the developer's account. Do not claim conformance just because
the project uses this kit.

## 1. Set the project rule

1. Get the required edition from the [official ASD-STE100 download page](https://www.asd-ste100.org/STE_downloads.html).
   Issue 9 (15 January 2025) is the edition identified by the [official FAQ](https://www.asd-ste100.org/STE_faq.html)
   when this kit was prepared. A contract or project can require a different edition.
   Pin the project edition in the scope file and change it only after review.
2. Merge [the rule section](AGENTS-section.md) into the target repository's **root
   `AGENTS.md`**. Keep the existing instructions. Point other project agent/editor
   instruction files at the same rule and scope instead of maintaining copies. A
   human reviewer must enforce it when the client does not load `AGENTS.md`.
3. Copy [STE-SCOPE.md](STE-SCOPE.md), [STE-REVIEW.md](STE-REVIEW.md) and the
   [terminology template](ste-terms.csv) into the target project's `docs/`.
   Enumerate all in-scope English prose, the owner and review gate. Record and
   justify exclusions. Do not leave the template fields unresolved in a mandated project.

## 2. Use the standard and the terminology register

Use the pinned standard's writing rules and dictionary together. A dictionary entry
does not approve every meaning, use, or part of speech. For specialized terms,
record the actual name or verb, its controlled meaning, an evidence pointer, and its
reviewer. A glossary row does not override the standard's technical-term criteria.
Use exact UI labels, API names, warnings, identifiers and values when required;
do not silently rewrite literals or weaken their meaning. Review translations
under their own language requirements.

Get the official standard separately. This kit includes no copy of the official
PDF, dictionary, or rules text. Check ASD's terms before storing, distributing,
machine-converting or sharing any official material; do not substitute an unofficial
word list for the edition the project requires.

## 3. Check changed prose

Use [STE-REVIEW.md](STE-REVIEW.md) on every change that touches in-scope prose.
For CI, run the project's approved checker over the exact changed in-scope files
and fail on unresolved findings according to project policy. Treat an unavailable
required checker or reviewer as a blocked or incomplete check, not as a pass.
Maintain separate records for automation and qualified human review.

### Optional local Vale example

The [Vale example](vale/) catches one stylistic expression as a **project review
flag**, not an official STE dictionary or compliance checker. It needs an
explicitly installed Vale executable; no packages are fetched from the config.
From `vale/`, using the project's approved Vale version:

```text
vale --config=.vale.ini fixtures/clear.md
vale --config=.vale.ini fixtures/needs-review.md
```

Expect the first command to pass and the second to report
`ProjectSTE.ReviewPhrase` with a nonzero exit code. The same phrase in a code
span or fenced block should not be reported. The clean fixture proves only that
this example has no match; it is not a certified example. Merge an existing
`.vale.ini` instead of replacing it, point it at the approved styles, and limit
CI to the English prose listed in the scope file. Evidence and format:
[Vale config](https://vale.sh/docs/vale-ini),
[existence checks](https://vale.sh/docs/checks/existence),
[markup scopes](https://vale.sh/features/markup).
