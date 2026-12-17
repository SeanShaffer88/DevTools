# Offline translation resources

Start with [workflow](workflow.md) and fill the [brief](templates/brief.md). Use the
[format and tool guide](formats-and-tools.md) to choose an interchange format.
These original MIT examples support planning, drafting and review without a service.
They do not translate text or establish linguistic quality.

| Task | Local entry point |
| --- | --- |
| Software UI | Choose a [platform workflow and release checks](workflow.md#software-ui); use the [JSON checker](../tools/localization.py) for simple message dictionaries |
| Android strings | Existing [Android CSV converter](../../kotlin/tools/localization-csv.py), with documented limits |
| Documents and Markdown | Workflow document branch and stable [segments](templates/segments.csv) |
| Subtitles | Workflow subtitle branch and [SRT example](templates/captions.srt) |
| Terminology | [Glossary](templates/glossary.csv), reviewed for the specific audience |
| CAT interchange | [TMX 1.4b](templates/memory.tmx), [XLIFF 2.1](templates/interchange.xlf), [gettext PO](templates/messages.po) |

Run from the repository root with Python 3.11+:

```powershell
python development/tools/translation_qa.py --help
python development/tools/translation_qa.py development/translation/templates/segments.csv
python development/tools/localization.py development/resources/templates/localization --base en
python -m unittest discover -s development/tests -p test_translation_qa.py -v
```

The segment example is deliberately `draft`: QA returns 2 until a reviewer changes
its status after review. Exit 0 means supplied reviewed rows pass structural checks;
`reviewed` is metadata, not proof that a human reviewed meaning or release readiness.
Use `validate(path)` from the QA module for the same JSON-compatible report; invalid
input raises `Invalid` with a fixed reason code. The CLI returns JSON and exit 2 for
invalid input or findings. Diagnostics contain row numbers and codes, never bodies
or user-supplied IDs. Row numbers count CSV records, including the header, rather
than physical lines inside quoted multiline cells.

QA accepts only columns `id,source,target,context,status`, in that order, UTF-8 with
an optional leading BOM. It refuses links/reparse ancestors, UNC/device paths,
nonregular files, NUL, invalid CSV, empty/duplicate IDs, empty source/target,
unknown status, unsupported braces and placeholder set mismatches. Limits: 128 KiB,
2048 data records, 8192 characters per field. No glossary checks, conversion, ICU,
plurals, semantic review, playback, document layout or RTL rendering validation.

Keep working files private according to the brief. No engine, model, CAT tool or OCR
payload is included or assumed installed. [License](LICENSE) covers original content.
