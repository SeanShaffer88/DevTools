# AppWrap

Installer compiler, installer lifecycle, and PortableApps design.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/AppWrap)

## Developer lessons

- **Existing record:** [project developer notes](https://github.com/SeanShaffer88/AppWrap/blob/main/docs/DEVELOPMENT-NOTES.md) and [DevTools' launcher case study](../../../portableapps/docs/22-appwrap-portable-launcher-lessons.md) remain canonical for their subjects. Check the exact candidate commit: documentation, UI merge, CI and downloadable release are separate evidence.
- **Recovery and adoption:** early review found name-based process stopping and rollback that could hide a restoration failure. Verify the current implementation before assuming those bugs persist. Regress by running a second copy with the same name at another path, forcing an upgrade failure, and blocking restoration. Unknown installs must not be adopted without explicit identity evidence. A partially restored install must keep recovery data and report that it needs attention.
- **Release-sized migration check:** install a real prior package in a disposable Windows VM, seed settings, upgrade to the candidate without inventing a new destination, check exactly one valid uninstall entry, then test silent install and removal. Project import must preserve unsupported directives as findings, not execute foreign installer script or silently discard it. Use a known fixture before claiming compiler parity.
- **PortableApps trap:** the repository's release script is a product-specific packaging path, not a reusable customer backend. The reviewed script requires Setup-related inputs, assumes product identity/artwork and can clear its selected output directory in overwrite mode. For a future standalone PAF builder, stage only its own files; never reuse that clearing behavior. Setup and PAF should verify/retry separately; retain Data, verify relocation and distinguish a compiled package from proved portable runtime.
- **UI evidence:** DOM wiring does not exercise WebView2. For the classic editor verify the exact package, keyboard navigation, compact window reflow, mixed DPI, and generated preview before treating visual parity as proved.
