# HashPad

Portable workspaces, versioned frontend assets, and privacy.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/HashPad)

## Developer lessons

- URL fragments can contain workspace contents; “offline” does not mean those contents are hidden from recipients of a link. Review what the export encodes, protect passphrases, and avoid using personal data in share-link fixtures.
- Browser data is origin-scoped; a deployment rename does not move local snapshots. Test a deliberate export/import across origins. The earlier repack changed web assets/links with unchanged native executable; record both artifact identities and the WebView2 requirement.
