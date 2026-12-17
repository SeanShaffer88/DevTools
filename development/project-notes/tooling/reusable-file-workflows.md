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

## Choose a media runtime before you bundle it

Start with the job, not the dependency. The local [MediaKit](../../../windevkit/kits/MediaKit/) reads container headers without decoding. Use it for supported metadata, not for frame timestamps or subtitle extraction.

| Project | Media runtime choice | What was checked |
| --- | --- | --- |
| Snipit | Keep its pinned LGPL shared FFmpeg build for export. | All eight preset commands produced readable Windows outputs on a short H.264/AAC clip. The H.264 preset uses the Windows encoder. The Snipit package does not include FFprobe. |
| VideoToFrames and Feelprint | Keep a matched FFmpeg/FFprobe pair beside the app. Preserve explicit overrides. | Both Windows builds passed 47 VideoToFrames checks, including variable-rate video, GIF order, batch jobs, and resume. Feelprint matched nine decoded frame hashes and all presentation timestamps on an uneven-rate MP4. Compare with fresh data folders: its cache key is the source clip hash. |
| CtxDrop | Keep the full build for existing media actions. | Shrink to Size uses two-pass libx264. The shared candidate does not have libx264. Windows H.264 output alone does not prove size and quality parity. |
| ytTrayDL | Keep its full, app-managed tools and external override. | A frame-only pair does not cover hardware and conversion presets or the optional FFplay player. |
| aitools and DevTools | Keep a full build for the MP4 asset preset. Use an explicit encoder for optional stem processing. | The aitools preset calls libx264. A metadata-only tool does not need the full runtime. |

The shared candidate is the Windows x64 FFmpeg archive in [Snipit's pin](https://github.com/SeanShaffer88/Snipit/blob/e0a71db5a030875a24a789955c76a9d1e92960e4/tools/ffmpeg.json). Archive SHA-256: bb63313643f91add6ab97f546c216b07378476f4953f983c9e1c8875f4ff9558. The executable reports LGPL version 3 or later; the archive includes the version 3 license. Record the [exact build recipe](https://github.com/FFmpeg-Builds/FFmpeg-Builds/tree/d05871a37b5fc80e00714c708edec35c7b9ebfb0), source, enabled dependencies, and notices. Check the [FFmpeg distribution guidance](https://ffmpeg.org/legal.html) and applicable codec obligations before publishing. A checksum does not establish redistribution rights.

Keep both executables and the shared libraries together. Verify the installed or relocated package on clean Windows without relying on the system PATH. Compare output, not just exit codes. If the shared runtime changes, do not reuse checkpoints from the previous runtime.
