# Sift-File-Manager

File-manager integration and installer ownership.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Sift-File-Manager)

## Developer lessons

- **Old installer-specific issue:** a historical Sift review found stale Installed Apps and Start Menu entries, with an uninstaller relying on the running config's program name instead of recorded install identity. Qualify per-user/all-users installations with the actual registered slim executable and a similarly named unrelated program. Recheck current installer pin before attributing residue to Sift.
- **Platform boundary:** native Windows packaging and the optional browser app are separate; a fix for the optional browser path is not verification of the packaged file manager. Explorer verbs are not a promise that every shell extension is mirrored. Test the applicable entry point for native/context-menu changes.
