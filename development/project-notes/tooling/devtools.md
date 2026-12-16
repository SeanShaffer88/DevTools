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
