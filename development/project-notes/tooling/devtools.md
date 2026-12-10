# DevTools

Toolkit packaging checks, setup preservation, and evidence boundaries.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/DevTools)

## Developer lessons

- **Known setup regression:** a VS Code setup preview could write MCP config and apply could replace existing entries. The later source fix makes preview read-only and preserves unrelated inputs/servers. Use a disposable populated settings file; compare hashes after preview, apply one intended merge, then reapply and check idempotence. Do not run it on a live profile simply to see the result.
- **PortableApps validation:** earlier checks missed malformed package members in downstream builds. AppID case, required paths, root launcher, app/help icons, staged integrity and installed runtime are distinct checks. Validate exact byte case even on Windows; verify the actual built installer, not just its preparation folder.
- **Android runtime helper:** parse app/package/role from activity state and current FrameTimeline signal rather than assuming Android-version-stable output. Fake ADB validates parsing and command scope, not an attached device. Assert correct serial and package, and no writes to global device settings.
- **Release landings:** never treat missing artifact uploads, host-dependent check skips or manual evidence as a pass. Use `development/tools/library.py audit` for catalog structure and native tests for native helpers; different layers prove different things.
