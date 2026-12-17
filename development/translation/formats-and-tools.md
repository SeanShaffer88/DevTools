# Formats and optional offline tools

These original templates are minimal examples, not full standards implementations,
validators or converters. Links below are primary-source pointers, not cached
manuals or evidence of installed tools or certified interoperability.

| Format | Useful for | Example limits and official reference |
| --- | --- | --- |
| JSON | Application message dictionaries | Existing nested string/simple-placeholder checker; [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259) does not define localization semantics |
| Android XML / CSV | Existing Android string exchange | [Local converter](../../kotlin/tools/localization-csv.py) has arrays/plurals and markup-loss limits; [Android string resources](https://developer.android.com/guide/topics/resources/string-resource) |
| gettext PO | Message catalogs | UTF-8 singular examples only; no plural/fuzzy or complete catalog checking; [GNU gettext manual](https://www.gnu.org/software/gettext/manual/gettext.html) |
| TMX 1.4b | Translation memory exchange | Two plain-text segments, xml:lang, no external DTD; [TMX 1.4b specification](https://www.ttt.org/oscarStandards/tmx/tmx14b.html) |
| XLIFF 2.1 | Bilingual work exchange | Core file/unit/segment only, namespace urn:oasis:names:tc:xliff:document:2.0 and version 2.1; [OASIS specification](https://docs.oasis-open.org/xliff/xliff-core/v2.1/os/xliff-core-v2.1-os.html) |
| SRT | Timed captions | Two UTF-8 cues; no parser or playback check; [Library of Congress format description](https://www.loc.gov/preservation/digital/formats/fdd/fdd000569.shtml) |

CSV in this pack follows the exact documented headers, quoting commas and embedded
newlines. It is the bounded QA tool's own exchange contract, not a universal CAT
format. Placeholder parity compares simple name sets and does not compare repeated
occurrence counts. Review repeated substitutions manually.

## Optional preparation checklist

1. Choose an approved local CAT, machine translation or OCR tool for the task.
   For human translation, [Poedit](https://poedit.com/) edits gettext catalogs and
   [OmegaT](https://omegat.org/) reuses translation memories. Use
   [Translate Toolkit](https://docs.translatehouse.org/projects/translate-toolkit/en/latest/)
   for supported conversions or
   [Argos Translate](https://argos-translate.readthedocs.io/en/latest/) for optional
   machine drafts. These tools are not bundled or tested here. Verify the selected
   edition, language pair and format; keep cloud features off for private material.
2. Separately verify the selected release, origin, version, archive hash and license.
   Review every model and language-pair package's origin, hash, license and storage
   needs. A program license does not establish model redistribution permission.
3. Check required runtimes and complete dependency closure for the selected target.
   Prepare them only under the task's authorization; this guide runs no installers,
   downloads, models or services.
4. Use original nonprivate samples to test the actual tool with networking disabled
   by the approved environment. Confirm startup, import/export, data paths and that
   required features work offline. Record observed results and remaining gaps.
5. Freeze exact tool/model identities and licenses with the source revision. Keep
   reusable modules separate from task source and translation memories. Repeat
   affected checks when any identity changes; do not infer quality from tool presence.

## Document extraction

Consult the canonical [local resource index](../resources/README.md) and the
[dependency guide](../guides/dependencies.md) before preparing extraction tools.
No document parser or OCR engine is bundled by this pack. Preserve original files,
page/segment mapping and extraction settings. Compare extracted text with source
pages before translating; inspect the final rendered artifact separately.
