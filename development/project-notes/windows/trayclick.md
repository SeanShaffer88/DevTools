# TrayClick

A migration fixture, not proof of arbitrary installer parity.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/TrayClick)

## Developer lessons

- The earlier AppWrap review chose TrayClick's existing per-user Inno build as a concrete migration fixture. Its script requires externally supplied literal version/tag values; do not strip that guard simply to make an importer test pass. Verify actual installer behavior after building.
- Compare one clean install and previous-to-new upgrade with settings/shortcuts intact and one valid uninstall entry. Its hotkey operates on a real mouse; use controlled harmless UI and explicit consent for any desktop activation.
