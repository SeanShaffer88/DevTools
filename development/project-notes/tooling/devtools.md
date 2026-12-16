# DevTools

Toolkit packaging checks, setup preservation, and evidence boundaries.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/DevTools)

## Developer lessons

- **Known setup regression:** a VS Code setup preview could write MCP config and apply could replace existing entries. The later source fix makes preview read-only and preserves unrelated inputs/servers. Use a disposable populated settings file; compare hashes after preview, apply one intended merge, then reapply and check idempotence. Do not run it on a live profile simply to see the result.
- **PortableApps validation:** earlier checks missed malformed package members in downstream builds. AppID case, required paths, root launcher, app/help icons, staged integrity and installed runtime are distinct checks. Validate exact byte case even on Windows; verify the actual built installer, not just its preparation folder.
- **Android runtime helper:** parse app/package/role from activity state and current FrameTimeline signal rather than assuming Android-version-stable output. Fake ADB validates parsing and command scope, not an attached device. Assert correct serial and package, and no writes to global device settings.
- **Release landings:** never treat missing artifact uploads, host-dependent check skips or manual evidence as a pass. Use `development/tools/library.py audit` for catalog structure and native tests for native helpers; different layers prove different things.

## Verify long desktop labels without confusing the evidence

Render the product controls at the minimum and common logical sizes. Put a long, unbroken identifier with Unicode in each adjacent column. Check that the rectangles do not overlap or cross the visible width. Check that the framework still exposes each full name. Restore unbounded labels temporarily and confirm that the regression test fails.

Use [UiProbeKit](../../../windevkit/kits/UiProbeKit/README.md) on a real window owned by the test process. Record the launch conditions, the measured window DPI, and any difference between what is visible and what the Windows provider exposes. A rendered rectangle or generated name is not proof of Narrator speech. A mixed-DPI test needs two measured monitor scales, not image zoom.

Reuse the [aitools transfer recovery fixture](https://github.com/SeanShaffer88/aitools/tree/main/harnesses/testing/transfer-recovery) for independent file hashes. It can detect unintended data changes, but cannot verify button names, focus, spoken feedback, or display behavior.

### Reacquire the intended window during native UI checks

Do not assume the first visible top-level handle for a process is its
interactive window. Toolkits can create more than one window during
startup. A legitimate window with an empty UI Automation tree can be
the wrong target. Poll for a unique matching process and expected
title or other stable identity. Reacquire it before a new tree snapshot
and check ownership again before an action. Do not repeat an action
after an ambiguous result. Use a timeout outside the provider call.

When the first probe cannot distinguish a client problem from a
provider problem, test both a known working Win32 or WinForms control
and a minimal app with the same framework as the candidate. Compare
with a separate native Microsoft UI Automation client using MTA and
Raw View. Verify that an action changes synthetic state. In one
Windows 11 x64 test, the first handle exposed one node; a later handle
from the same process exposed nine nodes and allowed the button to be
invoked. The existing UiProbeKit then passed after the test located the
titled window on each read. This does not establish speech, keyboard
focus order, mixed DPI, or compatibility for other apps.

For an audio-only clip from a synthetic desktop test, reuse the [aitools
offline Windows speech readback harness](https://github.com/SeanShaffer88/aitools/tree/7587fb603335a5ede6303e0afaee914dc11ab452/harnesses/windows/speech-readback).
Establish the real screen reader and selected control in the same bench.
Compare the recognized text to the expected phrase. Preserve misheard
words and incomplete recordings as limits, not passes.

Before moving an app between monitors, use the [aitools display
inventory](https://github.com/SeanShaffer88/aitools/tree/3cc35f9ace50ef28efd3e4e2ddb805953e047a69/harnesses/windows/display-inventory)
to verify actual Windows DPI and each usable work area. The full monitor
rectangle includes the taskbar. Give the app a short settling interval,
then compare the old and new bounds. A fit at one work-area size does
not establish a fit at the same scale on a smaller display.

For a transfer journal fixture, use the [aitools synthetic receipt replay](https://github.com/SeanShaffer88/aitools/blob/b254bc4635ea9f464cd2c400484b4a2c5d08ca7c/harnesses/testing/transfer-recovery/README.md#synthetic-move-receipt-replay).
Assert every prefix before the observed outcome stays incomplete. Separate
an intent, API acknowledgement, and an independent observation. A trace
does not authorize source removal or establish power-loss safety.

For a VM power-cut test, make the fixture’s own boot marker durable before
arming the child. In one Windows NTFS trial, an ordinary write left a file
with the expected length but all zero bytes after the cut. The observer
started, but could not parse the marker. This was a test prerequisite
failure, not evidence that the transfer recovered or lost data.

Use an exclusive create, write-through and an explicit disk flush for a
small marker, then read it back before arming. Record the armed boot token
in a separate host witness, require a different boot after the cut, and
check the marker contents rather than the file length. A corrected
Windows VM trial reached the native file checks on first logon. A passed
fixture qualifies only the checkpoint and configuration under test, not
a physical power loss or a different release binary.

Use the [Windows NTFS rename probe](https://github.com/SeanShaffer88/aitools/blob/1f80fa1125641110065de97317949db134546bb3/harnesses/testing/transfer-recovery/README.md#native-ntfs-rename-probe)
to test a no-replace rename on synthetic files. It checks the collision
and independently checks the file ID, digest, write time, origin marker,
and unrelated sentinel. A passing probe is not a product release check.
