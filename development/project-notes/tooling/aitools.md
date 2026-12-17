# aitools

Reusable development tools and safe app/asset test defaults.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/aitools)

## Developer lessons

- **Android preset is a reference:** choose Debug and an explicit target package/serial. Review the install/uninstall behavior first; do not reset data or clear a prior package to resolve a signing conflict. A device reinstallation test belongs on a disposable emulator when preserving a real save would be at risk.
- **Dry-run trap (reviewed snapshot):** the asset-check path could stage an addon before a later dry-run branch. Inspect the selected revision before using dry-run on a checkout. Use a disposable copy and hash the tree before and after when a preview must be truly read-only.
- **Dependency discipline:** import selected licensed small assets or tools only when they solve an actual need. Version and source notes are not proof an installed tool is configured or safe to execute.
