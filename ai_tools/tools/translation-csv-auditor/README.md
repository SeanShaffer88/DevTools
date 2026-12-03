# TranslationCsvAuditor

Audit Godot CSV translation files for structural defects, placeholder drift, and project wiring before a localization handoff reaches a build. Read-only: it never imports, edits, or translates files, and never runs Godot.

```powershell
python -m ai_tools translation-csv-auditor C:\Game
python -m ai_tools translation-csv-auditor C:\Game\localization\strings.csv --source-locale en --require-complete
python -m ai_tools translation-csv-auditor C:\Game --check-usage --text
```

Argument: a Godot project directory (containing `project.godot`) or a single `.csv` file. In project mode every `.csv` is audited unless its `.import` sidecar sets `importer="keep"` or `"skip"`.

Options:

- `--delimiter comma|tab|semicolon` — override the CSV delimiter. Default: comma, or the delimiter recorded in the file's `.import` sidecar in project mode.
- `--source-locale <tag>` — the locale column other columns are compared against. Default: `en` when present, otherwise the first locale column.
- `--require-complete` — report empty translations as errors instead of warnings.
- `--check-usage` — also cross-check literal `tr()`/`tr_n()`/`atr()`/`translate()` keys in `.gd`/`.cs` scripts against the audited CSVs (project mode).
- `--max-files` — scan bound, default 20,000 (maximum 50,000).
- `--text` — human-readable output instead of compact JSON.

Findings (JSON v1 `findings[]` / normalized `issues[]`):

| Code | Severity | Meaning |
| --- | --- | --- |
| `CsvBom` | error | UTF-8 BOM present; Godot requires CSV translations without a byte order mark. |
| `CsvEncoding` | error | File is not valid UTF-8. |
| `CsvParse` / `CsvEmpty` / `CsvHeader` | error | Unparsable CSV, no rows, or no locale columns. |
| `CsvDuplicateLocale` | error | The same locale tag heads more than one column. |
| `CsvDuplicateKey` | error | A key repeats; Godot keeps only the last occurrence. |
| `CsvEmptyKey` | error | A non-plural row has an empty key cell. |
| `CsvRowWidth` | error/warning | More cells than the header (error) or fewer (warning). |
| `CsvPlaceholderMismatch` | error | Printf (`%s`, `%d`, `%05.2f`, …) or `String.format()` brace (`{name}`, `{0}`) placeholders differ from the source locale. |
| `CsvEmptyTranslation` | warning (error with `--require-complete`) | A locale cell is empty. |
| `CsvLocaleTag` | warning | A column header does not look like a Godot locale tag. |
| `CsvNewlineMismatch` / `CsvEdgeWhitespace` | warning | Line-break count or edge whitespace differs from the source. |
| `CsvSpecialColumnVersion` | warning | `?plural`/`?context` columns (Godot 4.6+) used while project features report an older version. |
| `CsvUnregistered` / `CsvTranslationFileMissing` | warning | A generated `.translation` is not registered in `internationalization/locale/translations`, or is registered but absent on disk. |
| `CsvMissingKey` | warning | A literal `tr()` key is absent from every audited CSV (Godot returns the key itself at runtime). |
| `CsvUnusedKey` | info | A CSV key is not referenced by any literal `tr()` call. |

Exit codes: `0` pass (warnings may remain), `1` invalid input/runtime/IO error, `2` an error-severity finding. Output carries `files[]` with per-file locale/key counts and `limitations[]`. `--text` renders a compact human-readable report; JSON (default) uses the shared agent envelope (`status`, `summary`, `issues[]`).

Limitations: locale tags are checked for syntax, not against the engine's full locale list; placeholder comparison follows Godot's `%` operator specifiers (`s c d o x X f v`) and `String.format()` braces; registration checks expect editor-generated `.translation` files, so a fresh checkout may legitimately report them missing; usage cross-checks see only literal script keys, not dynamic keys, scene auto-translation, or PO/gettext catalogs; `?plural` continuation rows are checked for width and placeholders against the parent row, not plural-rule correctness.

Source and license: original implementation under this repository's MIT license. Format rules follow the official Godot documentation (localization spreadsheets, `ResourceImporterCSVTranslation`, and GDScript format strings); no external code was copied. See [`docs/GODOT-TOOL-RESEARCH-2026-12.md`](../../../docs/GODOT-TOOL-RESEARCH-2026-12.md).
