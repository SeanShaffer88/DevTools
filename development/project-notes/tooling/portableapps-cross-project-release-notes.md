# PortableApps cross-project release notes

Shared compiler and installer verification for downstream projects.

[Project notes index](../README.md)

## Developer lessons

- Canonical cases: [real-project lessons](../../../portableapps/docs/21-lessons-from-real-projects.md), [AppWrap launcher](../../../portableapps/docs/22-appwrap-portable-launcher-lessons.md), [root causes and shared tooling](../../../portableapps/docs/24-paf-failure-root-cause-and-shared-tooling.md), [Purgeon](../../../portableapps/docs/25-purgeon-developer-notes.md), [ArenaDesktop](../../../portableapps/docs/26-arenadesktop-developer-notes.md).
- Regenerate launchers from a pinned official tool rather than expecting generated binaries in a clean checkout. Verify embedded branding in final output, exact path case, install then relocate/run/exit, and version-2 upgrade with Data unchanged. Only use app-specific fallback launchers when documented and already permitted.
- For notes and releases, tag the exact merged commit that already includes the developer note, not a tag ahead of it. Preserve release history and artifacts; do not retry publication by moving a published tag.
