# Reusable file and asset workflows

[Project notes index](../README.md) · [Target, device, and asset budgets](../../../resources/quality/v1/target-budgets.md)

These are reference and design patterns, not implemented features. The public sources explain file formats or existing tools; no third-party code or assets were acquired or run. Check a candidate's exact version and license before adopting it.

## Contextual extraction: keep the selected item and its source context

- Index the container without launching its normal editor. Use document relationships (and presentation slide order), message attachment metadata, or stream descriptors to identify a part. A shared image can appear on several slides; show each relationship while retaining the same original bytes. A folder of embedded media alone does not establish slide order.
- For presentations, start with the [Open XML read-only guide](https://learn.microsoft.com/en-us/office/open-xml/presentation/how-to-open-a-presentation-document-for-read-only-access) and [PresentationML structure](https://learn.microsoft.com/en-us/office/open-xml/presentation/structure-of-a-presentationml-document). For media, use [ffprobe's stream report](https://ffmpeg.org/ffprobe.html#Main-options) as a read-only reference. Inspect available streams before showing actions. Extraction can require a new container without re-encoding the selected stream; do not describe that as a byte-identical file.
- Materialize only the selected part. Use a fresh destination, handle collisions without overwriting, keep output names inside the selected folder, and bound archive and media input. Never resolve external relationships, execute macro content, open URLs from untrusted inputs, or open attachments automatically.
- Synthetic checks: re-used image, reordered slides, package without media, mislabeled attachment, two matching names, and media with no subtitle stream. Compare the selected part's bytes to the packaged bytes when the action promises an original copy. Test the actual drag target as well as saving to disk. [File Juicer](https://echoone.com/filejuicer/formats/msoffice) is a workflow reference for extraction, not a source dependency.

## Diagnose the format without changing the original

- Check more than the filename. A bounded signature and structural check can distinguish an extension mismatch from a damaged or unsupported file. For example, WebP uses a RIFF container with its own identifying fields ([RFC 9649](https://www.rfc-editor.org/rfc/rfc9649.html)); a generic RIFF header is not enough. [File Viewer Plus identification](https://fileviewerplus.com/support/file_identification) is a UI comparison, not a validation oracle.
- Give the evidence, the confidence, and one safe next action. Offer a correctly named copy only after a type mismatch is confirmed; renaming a copy does not convert it. A truncated input or inconclusive match should not offer a repair that could hide damage. Do not change the source.
- Synthetic checks: valid bytes with a wrong extension, same signature but truncated structure, oversized input, unsupported type, existing output, and confirmation that the original hash is unchanged.

## Make hardware-tier assets repeatable before testing

- Start with the existing [target budget checklist](../../../resources/quality/v1/target-budgets.md) and [Godot authoring and import references](../../../godot/reference/github-godot-tools.md). Keep source assets unchanged. Make each tier a versioned profile with explicit texture, audio, and model choices. Use installed tools when they meet the need; do not force a runtime dependency for an authoring step.
- Build into separate output folders. Record source and output hashes, tool and profile versions, per-asset decisions, and skipped or failed items. A size estimate or successful converter exit does not qualify the actual exported artifact.
- Use one original fixture for each asset type. Verify expected transparency, audio looping, and model bounds, skin and animation where relevant. Export the intended preset and inspect its actual members, then measure memory, render quality, and frame time on a representative device. Never change gameplay timing by selecting an art tier.
