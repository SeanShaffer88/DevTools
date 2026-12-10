# Purgeon

Cleanup and recovery boundaries for installed applications.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Purgeon)

## Developer lessons

- **Existing record:** keep [Purgeon's developer notes](../../../portableapps/docs/25-purgeon-developer-notes.md) as the detailed packaging and runtime case study.
- **Undo is conditional:** deletion and uninstall records are recoverable only where a suitable backup or recorded change exists. Do not label the whole operation reversible. Test dry-run and completed restoration with one owned target, a changed target and an unrelated sentinel; retain additions made after the original snapshot.
- **Identity and portability:** verify the executable/package inspected, ownership of registry and filesystem entries, and preservation of PortableApps Data on upgrade. For destructive checks use a disposable machine/profile and report what was only inspected.
