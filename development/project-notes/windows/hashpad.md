# HashPad

Portable workspaces, versioned frontend assets, and privacy.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/HashPad)

## Developer lessons

- URL fragments can contain workspace contents; “offline” does not mean those contents are hidden from recipients of a link. Review what the export encodes, protect passphrases, and avoid using personal data in share-link fixtures.
- Browser data is origin-scoped; a deployment rename does not move local snapshots. Test a deliberate export/import across origins. The earlier repack changed web assets/links with unchanged native executable; record both artifact identities and the WebView2 requirement.

## Hardening batch, 2026-12-13

- **Scope and evidence:** HashPad hardening batch. PR #13 merged on 2026-12-13. Master head `b1ad52ed2c4b82d7f67c3c7529800a967c5c7e46`. HashPad is a fork of antonmedv/textarea. The default branch is master, not main. The local full gate and CI passed. No test ran on a real Windows machine.
- **What shipped:** the core split into classic scripts `viewer.js`, `snapshots.js`, and `autolock.js`. ESLint flat config, Prettier, and a JSDoc plus `tsc --checkJs` check now run in CI. HashVault gained auto-lock. It uses an idle timeout. It is off by default. It seals the text before it locks. The CSP is strict, with two documented exceptions. The LICENSE gained fork lines. The ROADMAP gained concrete milestones. Dependabot, `CONTRIBUTING.md`, issue templates, and `SECURITY.md` landed. In-tree ZIP downloads are deleted. Releases hold the binaries. Checksums and provenance stay in the tree. New `node:test` unit tests cover vault and wire-format edge cases.
- **Trap:** connector `push_files` failed with 403 on tree creation for this repo. `create_or_update_file` worked, but a per-file loop breaks the batching rule. The fix that worked was the cloud browser upload page, one folder per batch. File-page deletions removed the four ZIPs. The remote tree was verified by blob SHA against the gated local commit.
- **Trap:** the GitHub Actions live view lagged by several minutes. A desktop job looked stuck in "Post Run actions/checkout@v4" for over 6 minutes. The job had in fact succeeded in about 1 minute 18 seconds. Reload the run page and open the job page before you call a job stuck, cancel it, or re-run it.
- **Trap:** the strict CSP (`default-src 'none'`) blocked the regex tool's `blob:` worker. The fix is `worker-src 'self' blob:`. The reason is written in `SECURITY.md`. Inline script and style stay only inside the single-file standalone export. That export still blocks network, frames, and objects.
- **Note:** Prettier uses the repo style: no semicolons, single quotes. Compact legacy files keep their style. They stay out of the format check. `CONTRIBUTING.md` states this limit.
- **Note:** secret scanning is a repo Settings switch. No connector tool can enable it. `SECURITY.md` gives the exact Settings path. It stays an owed owner step until the owner enables it.
- **Note:** no code-signing certificate exists. The Windows build stays unsigned. The README and the desktop docs give the exact SmartScreen steps.
- **Unverified:** the Windows SmartScreen flow and the tray build on a real Windows machine.
