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

Use the existing JSON checker for nested strings and simple `{name}` placeholders.
Use the existing Android converter for its supported strings/CSV round trip; it
has arrays/plurals and markup-loss limits. Do not treat interchange examples as a
replacement converter. Test long labels, truncation, keyboard flow, font fallback,
Unicode combining characters, plurals and RTL direction in the actual target UI.
Simple placeholder sets do not validate ICU/CLDR or substitution order/count rules.
Have the target-language reviewer inspect real rendering and interactions.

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
