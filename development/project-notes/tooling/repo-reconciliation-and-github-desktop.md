# Repo reconciliation and GitHub Desktop

Safe synchronization of a multi-repo Windows workspace.

[Project notes index](../README.md)

## Developer lessons

- **Fetch is not reconcile:** a working tree and branch tip can still differ after successful fetch. Inspect current branch, upstream, remote identity, ancestry and worktree cleanliness for each checkout before any merge or push.
- **Do not delete uncertain state:** distinguish untracked work, detached commits, intentionally local repositories, duplicate checkouts and stale desktop entries. A GitHub Desktop entry can be removed without touching the folder; verify one mapping per desired local path. Never archive or recycle a private local project merely because it lacks a remote.
- **Use an audit snapshot:** record the before/after refs and whether each repo was cloned, fetched, fast-forwarded, redirected or left for review. Preserve worktrees and do not assume equal directory names mean equal origins.
