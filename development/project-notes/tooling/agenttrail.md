# AgentTrail

Local assistant activity capture and checkpoint rollback.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/agent-action-recorder)

## Developer lessons

- **Bounded checkpointing:** v1.4.1's source review reported the checkpoint refuses included files over 2 MiB and does not automatically exclude a Godot cache. Validate in a disposable small checkout, limit the explicit scope, and exclude generated/cache trees before relying on rollback.
- **Privacy and proof:** activity logs replay in dry-run by default; commands/arguments and hidden tokens are still sensitive. Redact before any share, and verify undo with user edits added after the checkpoint so later work is not destroyed.
