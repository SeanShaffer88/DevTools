# Snapshotted CLI suite

Existing local-AI entry points across projects.

[Project notes index](../README.md)

## Developer lessons

- Prefer a project's real engine and stable JSON schemas over adding a parallel MCP layer. Test full entry-point behavior (stdout, exit code, no window/network by default, one required action and one rejected action).
- Review baseline source before claiming parity. Where Git branches have similar names, compare tracking, local working changes and actual ancestry before pushing or fast-forwarding. Never infer a clean worktree from a successful fetch.
