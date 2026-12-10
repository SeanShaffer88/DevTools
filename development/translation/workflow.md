# Translation workflow

1. Record source and target locales, domain, audience, tone, owner, reviewer and
   acceptance criteria in the brief. Specify regional choices and context for short
   UI strings. Confirm permission to process and retain the source material.
2. Classify privacy before using any tool. Keep confidential sources and translation
   memories in approved local storage. External upload needs separate authorization.
   Redact screenshots and context samples before sharing them.
3. Freeze the source revision and record hashes, paths and extraction tool versions.
   Keep a read-only source copy. Assign stable segment IDs and record surrounding
   context, product state, constraints and glossary decisions. Do not reuse IDs for
   different source text.
4. Draft in a working copy. Preserve URLs, code, legal/product names, markup and
   placeholders unless a reviewer explicitly approves a specific change. Retain the
   original source alongside the draft. Mark incomplete work `draft`.
5. Review meaning, omissions, tone, terminology, numbers and punctuation against
   the frozen source. Resolve questions with the owner. Record reviewer, date,
   decisions and source identity outside the status column; set `reviewed` only
   after the agreed review. Run structural QA as a separate check.
6. Compare source identities before approval. Changed source invalidates affected
   review; re-extract and review those segments. Obtain owner approval against the
   exact final files. Keep a dated handoff with checks, open issues and rollback copy.

## Software UI

Keep translations in the resource format the project already uses. Choose a route:

| Project | Start here |
| --- | --- |
| Windows desktop | For .NET, use the project's [resource files](https://learn.microsoft.com/en-us/dotnet/core/extensions/localization) and test that its [locale resource assemblies](https://learn.microsoft.com/en-us/dotnet/core/dependency-loading/loading-resources) load from the shipped package. For native or Rust apps, keep the existing resource tables and test the same fallback behavior. |
| Android (Kotlin/Compose) | Use [Android string resources](https://developer.android.com/guide/topics/resources/string-resource) with a complete default `res/values/strings.xml`. Keep arrays, plurals and styled text in native XML unless the chosen exchange tool proves it can preserve them. Use [Android pseudolocales](https://developer.android.com/guide/topics/resources/pseudolocales) in a test build: `en-XA` lengthens text and `ar-XB` tests right-to-left layout. |
| Godot (desktop or Android) | Keep the project's [CSV](https://docs.godotengine.org/en/stable/tutorials/i18n/localization_using_spreadsheets.html) or [gettext PO](https://docs.godotengine.org/en/stable/tutorials/i18n/localization_using_gettext.html) catalog. Use `tr()` and `tr_n()` where appropriate. CSV contexts and plurals require Godot 4.6 or later. Run [pseudolocalization](https://docs.godotengine.org/en/stable/tutorials/i18n/pseudolocalization.html) and check that the exported game includes the target catalogs and fonts. |
| Web UI | Reuse the [local web example](../examples/accessible-web/README.md) for simple message dictionaries and use the platform's [Intl API](https://tc39.es/ecma402/) for dates, numbers and plurals. Set the correct document language and text direction. |
| WoW addon | Follow the [addon localization guide](../../wow-addons/docs/14-localization.md). Check the default locale loads first from the `.toc` and test in the exact client you support. Preserve the order and types of unnumbered `%s`/`%d` arguments; they are not named placeholders. |

### Release checks

1. **Before translation:** Keep message IDs, settings keys and machine-readable
   output stable. Send whole sentences with context instead of joining translated
   fragments. Document supported locale tags and fallback; use
   [BCP 47 language tags](https://www.w3.org/International/articles/language-tags/)
   where the platform expects them, and map them to runtime identifiers rather
   than changing existing resource paths or saved settings.
2. **Before merging translations:** Check for missing or obsolete keys and
   mismatched placeholder names, positions, types or counts with the project
   formatter. Use the runtime's [locale-specific plural rules](https://cldr.unicode.org/index/cldr-spec/plural-rules)
   where applicable, including plural forms English does not use. The DevTools
   JSON checker supports nested strings and simple `{name}` placeholders only;
   its report does not prove message formatting or grammar.
3. **Before shipping:** Test the actual installed/portable build, export or
   addon ZIP with one long-text locale, an unsupported locale (confirm fallback)
   and a real right-to-left locale if supported. Check text clipping, missing
   letters, keyboard/focus order, mixed-direction filenames and localized
   numbers/dates. Run a pseudolocale first to spot layout failures; it cannot
   replace a fluent review of real strings in context. Record the build, locales
   and checks that actually passed.

## Documents and Markdown

Keep heading structure, links, code fences, tables and markup stable. Store context
with segments rather than stripping formatting blindly. Compare final links and
code blocks with the frozen source. Review the rendered document or exported PDF
for page breaks, references, Unicode, fonts, RTL and tables. Local extraction notes
live in the [document extraction reference](formats-and-tools.md#document-extraction).
OCR needs source-image comparison for names, numbers and omissions.

## Subtitles

Preserve cue numbers and timestamps in the SRT example. Store scene/speaker context
outside displayed dialogue. Review reading speed, line breaks, overlap, speaker
changes and synchronization in actual playback. Do not assume CSV QA parses SRT or
proves timing preservation. Review translated subtitles alongside the original video.

## Glossary and memory

Glossary columns are source, target, source_locale, target_locale, context and status.
Replace the fictional example and remove unused rows; do not leave empty CSV rows.
Keep separate approved terminology for different audiences or product meanings.
Record the locale pair and source identity before reusing a memory. TMX and XLIFF
samples are minimal, inert examples; test the selected CAT tool with original
nonprivate samples before importing real work. Review model output as a draft.
