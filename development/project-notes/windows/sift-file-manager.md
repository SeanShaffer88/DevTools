# Sift-File-Manager

File-manager integration and installer ownership.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Sift-File-Manager)

## Developer lessons

- **Old installer-specific issue:** a historical Sift review found stale Installed Apps and Start Menu entries, with an uninstaller relying on the running config's program name instead of recorded install identity. Qualify per-user/all-users installations with the actual registered slim executable and a similarly named unrelated program. Recheck current installer pin before attributing residue to Sift.
- **Platform boundary:** before 1.12.0, the native Windows release and the full browser app were separate delivery paths. Confirm what the exact release and launch path actually load. Explorer verbs are not a promise that every shell extension is mirrored. Test the applicable entry point for native/context-menu changes.

- **Delivery and upgrade are separate:** [v1.12.0](https://github.com/SeanShaffer88/Sift-File-Manager/releases/tag/v1.12.0) Setup added a full app launched in the browser; the native preview remains separate. A tag and GitHub's automatic source archives can appear before the [tag job](https://github.com/SeanShaffer88/Sift-File-Manager/actions/runs/48645831871) uploads its binaries. Verify final job state, exact asset names/hashes, and the README download route. Then use the published predecessor and candidate in a disposable Windows 11 x64 account to test settings, a single uninstall entry, and normal removal; hosted CI is not that result.
- **Portable entry-point trap:** [the v1.12.0 launcher](https://github.com/SeanShaffer88/Sift-File-Manager/blob/v1.12.0/native/launcher/src/main.rs#L61-L76) resolves its payload relative to its own executable and defaults to local-profile data; the [pinned packer](https://github.com/SeanShaffer88/CrimsonInstall/blob/v0.15.0/src/paf.rs#L986-L1032) copies a root launcher while putting the payload below it. This is source evidence, not a reproduced Windows failure. Check the actual installed PAF by starting its root launcher without an installed runtime on PATH, then verify Data location, drive-letter move, and host-state cleanup. Hashes and a valid extracted tree do not prove launch behavior.
- **Import means usable state:** [the v1.12.0 OneCommander apply route](https://github.com/SeanShaffer88/Sift-File-Manager/blob/v1.12.0/server/index.mjs#L1157-L1179) stores paths and returns a count. Regress whether the user can open the imported session without replacing open tabs, and whether missing, duplicate, or unsupported items are disclosed. This check is a recommendation, not verified UI behavior.
