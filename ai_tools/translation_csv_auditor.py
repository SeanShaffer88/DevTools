"""Audit Godot CSV translation files for structure, placeholder drift, and project wiring.

Read-only. Validates the documented Godot CSV translation format (UTF-8 without
BOM, ``keys,<locale>,...`` header, unique case-sensitive keys, ``_`` comment
columns, optional 4.6+ ``?plural``/``?context`` columns), compares printf-style
(``%s``, ``%d``, ``%05.2f`` ...) and ``String.format()`` brace (``{name}``,
``{0}``) placeholders against a source locale, and optionally cross-checks
``tr()``/``tr_n()`` keys and ``project.godot`` translation registration.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
import re
import sys

from .agent_reports import AgentArgumentParser, agent_error, text_report
from .common import MAX_FILE_BYTES, emit, finding, result
from .godot_project import (parse_packed_string_array, parse_settings, project_root,
                            relpath, resolve_res, walk_project)

DELIMITERS = {"comma": ",", "tab": "\t", "semicolon": ";"}
IMPORTER_DELIMITERS = {0: ",", 1: "\t", 2: ";"}
# Godot locale tags: 2-3 lowercase language letters, optional _Script/_REGION.
LOCALE_RE = re.compile(r"^[a-z]{2,3}(?:_[A-Za-z0-9]{2,8})*$")
SPECIAL_COLUMNS = {"?plural", "?context"}
# Godot's % operator specifiers: s c d o x X f v with + - . * and digit modifiers.
PRINTF_RE = re.compile(r"%%|%[-+0-9.*]*[scdoxXfv]")
BRACE_RE = re.compile(r"\{([^{}]*)\}")
TR_CALL_RE = re.compile(r'\b(?:tr|tr_n|atr|translate)\s*\(\s*&?("(?:\\.|[^"\\])*")')
USAGE_FINDING_CAP = 500


def _decode_godot_string(raw: str) -> str:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw[1:-1]


def printf_placeholders(text: str) -> list[str]:
    """Printf-style specifiers, ignoring the %% literal-percent escape."""
    return sorted(match for match in PRINTF_RE.findall(text) if match != "%%")


def brace_placeholders(text: str) -> list[str]:
    """String.format() brace placeholders ({name}, {0}, {})."""
    return sorted(BRACE_RE.findall(text))


def _newline_count(text: str) -> int:
    return text.count("\n") + text.count("\\n")


def _multiset_diff(source: list[str], translated: list[str]) -> tuple[list[str], list[str]]:
    """Order-independent (missing, extra) multiset difference."""
    missing = list(source)
    extra = list(translated)
    for token in translated:
        if token in missing:
            missing.remove(token)
    for token in source:
        if token in extra:
            extra.remove(token)
    return missing, extra


def _placeholder_diff(source: str, translated: str) -> dict | None:
    missing_p, extra_p = _multiset_diff(printf_placeholders(source), printf_placeholders(translated))
    missing_b, extra_b = _multiset_diff(brace_placeholders(source), brace_placeholders(translated))
    if missing_p or extra_p or missing_b or extra_b:
        return {"missingPrintf": missing_p, "extraPrintf": extra_p,
                "missingBrace": missing_b, "extraBrace": extra_b}
    return None


def _read_csv(path: Path) -> tuple[str | None, str | None, str | None]:
    """Return (bom_error, text, decode_error) for a bounded UTF-8 CSV read."""
    if path.stat().st_size > MAX_FILE_BYTES:
        return None, None, f"file exceeds {MAX_FILE_BYTES} byte limit"
    data = path.read_bytes()
    bom_error = None
    if data.startswith(b"\xef\xbb\xbf"):
        bom_error = "UTF-8 BOM present; Godot requires CSV translations without a byte order mark"
        data = data[3:]  # still audit the content so other problems are reported too
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return bom_error, None, f"not valid UTF-8: {exc}"
    return bom_error, text, None


def _parse_rows(text: str, delimiter: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text), delimiter=delimiter, strict=True))


def _classify_columns(header: list[str], findings: list[dict], rel: str) -> dict:
    locales: dict[str, int] = {}
    comments: list[int] = []
    special: dict[str, int] = {}
    for index, raw in enumerate(header[1:], start=1):
        tag = raw.strip()
        if tag.startswith("_"):
            comments.append(index)
        elif tag in SPECIAL_COLUMNS:
            special[tag] = index
        elif not tag:
            findings.append(finding("CsvEmptyHeaderCell", rel, "error",
                                    f"header column {index + 1} is empty; name it as a locale or _comment",
                                    column=index + 1))
        elif not LOCALE_RE.match(tag):
            findings.append(finding("CsvLocaleTag", rel, "warning",
                                    f"column {index + 1} header {tag!r} does not look like a Godot locale tag "
                                    "(e.g. en, pt_BR); use a valid locale or prefix it with _ for a comment",
                                    column=index + 1, locale=tag))
            locales.setdefault(tag, index)
        else:
            if tag in locales:
                findings.append(finding("CsvDuplicateLocale", rel, "error",
                                        f"locale column {tag!r} appears more than once",
                                        locale=tag, column=index + 1))
            else:
                locales[tag] = index
    return {"locales": locales, "comments": comments, "special": special}


def audit_csv(path: Path, rel: str, delimiter: str, source_locale: str | None,
              require_complete: bool, findings: list[dict],
              engine_version: tuple[int, int] | None = None) -> dict:
    """Audit one CSV file; append findings and return a per-file summary."""
    summary = {"path": rel, "keys": 0, "locales": [], "sourceLocale": None,
               "rows": 0, "specialColumns": []}
    bom_error, text, decode_error = _read_csv(path)
    if bom_error:
        findings.append(finding("CsvBom", rel, "error", bom_error))
    if decode_error:
        findings.append(finding("CsvEncoding", rel, "error", decode_error))
        return summary
    try:
        rows = _parse_rows(text, delimiter)
    except csv.Error as exc:
        findings.append(finding("CsvParse", rel, "error", f"CSV could not be parsed: {exc}"))
        return summary
    rows = [row for row in rows if any(cell.strip() for cell in row)]
    if not rows:
        findings.append(finding("CsvEmpty", rel, "error", "CSV file has no rows"))
        return summary
    header = rows[0]
    if len(header) < 2:
        findings.append(finding("CsvHeader", rel, "error",
                                "header must be keys,<locale>[,<locale>...]; no locale columns found"))
        return summary
    columns = _classify_columns(header, findings, rel)
    locales = columns["locales"]
    summary["locales"] = sorted(locales)
    summary["specialColumns"] = sorted(columns["special"])
    if not locales:
        findings.append(finding("CsvHeader", rel, "error",
                                "no locale columns found; every column after the key column is a comment"))
        return summary
    if columns["special"] and engine_version is not None and engine_version < (4, 6):
        findings.append(finding("CsvSpecialColumnVersion", rel, "warning",
                                f"?plural/?context columns need Godot 4.6+; project features report "
                                f"{engine_version[0]}.{engine_version[1]}",
                                specialColumns=sorted(columns["special"])))
    if source_locale is not None:
        if source_locale not in locales:
            findings.append(finding("CsvSourceLocale", rel, "error",
                                    f"requested source locale {source_locale!r} is not a column in this file",
                                    sourceLocale=source_locale))
            return summary
        source_tag = source_locale
    else:
        source_tag = "en" if "en" in locales else sorted(locales)[0]
    summary["sourceLocale"] = source_tag
    source_index = locales[source_tag]
    plural_index = columns["special"].get("?plural")

    seen: dict[str, int] = {}
    keys: list[str] = []
    last_key: str | None = None
    last_source: str = ""
    for row_number, row in enumerate(rows[1:], start=2):
        summary["rows"] += 1
        if len(row) > len(header):
            findings.append(finding("CsvRowWidth", rel, "error",
                                    f"row {row_number} has {len(row)} cells but the header has {len(header)}; "
                                    "extra cells shift translations into the wrong columns",
                                    line=row_number, cells=len(row), headerCells=len(header)))
            continue
        if len(row) < len(header):
            findings.append(finding("CsvRowWidth", rel, "warning",
                                    f"row {row_number} has {len(row)} cells but the header has {len(header)}; "
                                    "missing trailing cells read as untranslated",
                                    line=row_number, cells=len(row), headerCells=len(header)))
            row = row + [""] * (len(header) - len(row))
        key = row[0].strip()
        if key == "?pluralrule":
            continue
        is_plural_row = False
        if not key:
            if plural_index is not None and last_key is not None:
                # Plural continuation row: key and special columns stay empty.
                # Locales with fewer plural forms may leave cells empty here, so
                # only non-empty cells are placeholder-checked against the parent.
                is_plural_row = True
                source_value = last_source
            else:
                findings.append(finding("CsvEmptyKey", rel, "error",
                                        f"row {row_number} has an empty key cell", line=row_number))
                continue
        else:
            if key in seen:
                findings.append(finding("CsvDuplicateKey", rel, "error",
                                        f"key {key!r} is duplicated (rows {seen[key]} and {row_number}); "
                                        "Godot keeps only the last occurrence",
                                        key=key, line=row_number, firstLine=seen[key]))
            else:
                seen[key] = row_number
                keys.append(key)
            last_key = key
            source_value = row[source_index]
            last_source = source_value
        for tag, index in sorted(locales.items()):
            if index == source_index:
                continue
            value = row[index]
            if not value.strip():
                if not is_plural_row:
                    findings.append(finding("CsvEmptyTranslation", rel,
                                            "error" if require_complete else "warning",
                                            f"key {key or last_key!r} has no {tag} translation (row {row_number})",
                                            key=key or last_key, locale=tag, line=row_number))
                continue
            if not source_value.strip():
                continue
            diff = _placeholder_diff(source_value, value)
            if diff:
                findings.append(finding("CsvPlaceholderMismatch", rel, "error",
                                        f"key {key or last_key!r} {tag} placeholders differ from {source_tag}: "
                                        f"missing={diff['missingPrintf'] + diff['missingBrace']} "
                                        f"extra={diff['extraPrintf'] + diff['extraBrace']}",
                                        key=key or last_key, locale=tag, line=row_number, **diff))
            if is_plural_row:
                continue
            if _newline_count(value) != _newline_count(source_value):
                findings.append(finding("CsvNewlineMismatch", rel, "warning",
                                        f"key {key or last_key!r} {tag} has a different line-break count than "
                                        f"{source_tag} ({_newline_count(value)} vs {_newline_count(source_value)})",
                                        key=key or last_key, locale=tag, line=row_number))
            if (value != value.strip()) != (source_value != source_value.strip()):
                findings.append(finding("CsvEdgeWhitespace", rel, "warning",
                                        f"key {key or last_key!r} {tag} has leading/trailing whitespace that "
                                        f"{source_tag} does not (or vice versa)",
                                        key=key or last_key, locale=tag, line=row_number))
    summary["keys"] = len(keys)
    summary["keyList"] = keys
    return summary


def _import_options(csv_path: Path) -> dict:
    """Read the .import sidecar Godot writes for a CSV, when present."""
    sidecar = csv_path.with_name(csv_path.name + ".import")
    if not sidecar.is_file():
        return {}
    try:
        settings = parse_settings(sidecar.read_text(encoding="utf-8-sig", errors="replace"))
    except OSError:
        return {}
    params = settings.get("params", {})
    return {"importer": str(settings.get("remap", {}).get("importer", params.get("importer", ""))),
            "delimiter": params.get("delimiter")}


def _engine_version(settings: dict) -> tuple[int, int] | None:
    features = settings.get("application", {}).get("config/features")
    if not isinstance(features, str):
        return None
    best = None
    for tag in parse_packed_string_array(features):
        match = re.fullmatch(r"(\d+)\.(\d+)(?:\.\d+)?", tag)
        if match:
            version = (int(match.group(1)), int(match.group(2)))
            if best is None or version > best:
                best = version
    return best


def _check_registration(root: Path, summaries: list[dict], settings: dict,
                        findings: list[dict]) -> None:
    registered = settings.get("internationalization", {}).get("locale/translations")
    registered_list = parse_packed_string_array(registered) if isinstance(registered, str) else []
    registered_set = set(registered_list)
    for summary in summaries:
        csv_rel = summary["path"]
        stem = csv_rel.rsplit("/", 1)[-1].removesuffix(".csv")
        folder = csv_rel.rsplit("/", 1)[0] if "/" in csv_rel else ""
        for tag in summary["locales"]:
            expected = f"res://{(folder + '/') if folder else ''}{stem}.{tag}.translation"
            if expected not in registered_set:
                findings.append(finding("CsvUnregistered", csv_rel, "warning",
                                        f"{tag} translation {expected} is not listed in "
                                        "internationalization/locale/translations; it will not load at runtime",
                                        locale=tag, expected=expected))
            else:
                try:
                    resolve_res(root, expected, must_exist=True)
                except (OSError, ValueError):
                    findings.append(finding("CsvTranslationFileMissing", csv_rel, "warning",
                                            f"registered translation {expected} does not exist on disk; "
                                            "reimport the CSV in the editor",
                                            locale=tag, expected=expected))


def _check_usage(root: Path, files: list[Path], summaries: list[dict],
                 findings: list[dict]) -> None:
    known: set[str] = set()
    for summary in summaries:
        known.update(summary.get("keyList", []))
    used: dict[str, str] = {}
    for path in files:
        if path.suffix.lower() not in {".gd", ".cs"}:
            continue
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        if path.stat().st_size > MAX_FILE_BYTES:
            continue
        for match in TR_CALL_RE.finditer(text):
            key = _decode_godot_string(match.group(1))
            used.setdefault(key, relpath(root, path))
    emitted = 0
    for key, where in sorted(used.items()):
        if key not in known:
            if emitted >= USAGE_FINDING_CAP:
                findings.append(finding("CsvUsageTruncated", where, "info",
                                        f"usage findings capped at {USAGE_FINDING_CAP}; more keys were not reported"))
                break
            findings.append(finding("CsvMissingKey", where, "warning",
                                    f"tr()/translate() key {key!r} is not present in any audited CSV; "
                                    "Godot returns the key itself at runtime",
                                    key=key))
            emitted += 1
    for summary in summaries:
        for key in summary.get("keyList", []):
            if key not in used:
                if emitted >= USAGE_FINDING_CAP:
                    break
                findings.append(finding("CsvUnusedKey", summary["path"], "info",
                                        f"key {key!r} is not referenced by any literal tr()/translate() call",
                                        key=key))
                emitted += 1


def audit(target: Path, delimiter_name: str | None, source_locale: str | None,
          require_complete: bool, check_usage: bool, max_files: int) -> dict:
    findings: list[dict] = []
    summaries: list[dict] = []
    settings: dict = {}
    root: Path | None = None
    engine_version = None
    if target.is_dir():
        root = project_root(target)
        settings = parse_settings((root / "project.godot").read_text(encoding="utf-8-sig", errors="replace"))
        engine_version = _engine_version(settings)
        files = walk_project(root, {".csv"}, max_files=max_files)
        csv_files = []
        for path in files:
            options = _import_options(path)
            if options.get("importer") in {"keep", "skip"}:
                continue  # explicitly not imported as a translation
            csv_files.append((path, options))
    else:
        if target.suffix.lower() != ".csv":
            raise ValueError("target must be a Godot project directory or a .csv file")
        if target.is_symlink() or not target.is_file():
            raise ValueError("target CSV must be a regular file")
        csv_files = [(target.resolve(strict=True), {})]

    explicit_delimiter = DELIMITERS[delimiter_name] if delimiter_name else None
    for path, options in csv_files:
        delimiter = explicit_delimiter
        if delimiter is None:
            raw = options.get("delimiter")
            delimiter = IMPORTER_DELIMITERS.get(int(raw), ",") if isinstance(raw, (int, float)) else ","
        rel = relpath(root, path) if root else path.name
        summaries.append(audit_csv(path, rel, delimiter, source_locale, require_complete,
                                   findings, engine_version))
    if root is not None and summaries:
        _check_registration(root, summaries, settings, findings)
        if check_usage:
            all_files = walk_project(root, {".gd", ".cs"}, max_files=max_files)
            _check_usage(root, all_files, summaries, findings)
    if not summaries:
        findings.append(finding("NoTranslationCsv", str(target), "info",
                                "no CSV translation files were found (or all are importer=keep/skip)"))
    return {"findings": findings, "files": summaries}


def main(argv=None):
    parser = AgentArgumentParser(description=__doc__, report_tool="TranslationCsvAuditor")
    parser.add_argument("target", type=Path, help="Godot project directory or a single .csv file")
    parser.add_argument("--delimiter", choices=sorted(DELIMITERS), default=None,
                        help="CSV delimiter; default: comma, or the .import sidecar's delimiter in project mode")
    parser.add_argument("--source-locale", default=None,
                        help="locale column to compare placeholders against; default: en, else the first locale")
    parser.add_argument("--require-complete", action="store_true",
                        help="treat empty translations as errors instead of warnings")
    parser.add_argument("--check-usage", action="store_true",
                        help="also cross-check literal tr()/tr_n()/atr()/translate() keys in scripts (project mode)")
    parser.add_argument("--max-files", type=int, default=20_000)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="emit standard agent JSON (default)")
    output.add_argument("--text", action="store_true", help="emit a compact human-readable report")
    args = parser.parse_args(argv)
    try:
        if not 1 <= args.max_files <= 50_000:
            raise ValueError("--max-files must be from 1 to 50000")
        report = audit(args.target, args.delimiter, args.source_locale,
                       args.require_complete, args.check_usage, args.max_files)
        payload = result("TranslationCsvAuditor", report["findings"], files=report["files"],
                         limitations=[
                             "Static CSV QA only: it does not import, translate, or modify files, and does not run Godot.",
                             "Locale tags are checked for syntax, not against the engine's full locale list; unknown tags are warnings.",
                             "Placeholder comparison uses the source-locale column (default en, else first locale); "
                             "printf specifiers follow Godot's % operator (s c d o x X f v) and braces follow String.format().",
                             "Project mode checks registration of generated .translation files; those are produced by the editor import, "
                             "so a fresh checkout may legitimately report them missing.",
                             "Usage cross-check (--check-usage) only sees literal tr()/tr_n()/atr()/translate() keys in .gd/.cs scripts; "
                             "dynamic keys, scene auto-translation, and PO/gettext catalogs are out of scope.",
                             "?plural/?context columns (Godot 4.6+) are recognized; plural continuation rows are checked for width and "
                             "placeholders against the parent row, not against plural-rule correctness.",
                         ])
        if args.text:
            print(text_report(payload))
        else:
            emit(payload)
        return 2 if not payload["valid"] else 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        if args.text:
            print(f"TranslationCsvAuditor: error: {exc}")
        else:
            print(json.dumps(agent_error("TranslationCsvAuditor", str(exc)), ensure_ascii=False,
                             separators=(",", ":")), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
