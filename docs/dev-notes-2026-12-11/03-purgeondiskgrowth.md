# PurgeonDiskGrowth — developer notes

> **Review:** Verify junction boundaries and unchanged snapshots on fixtures before scanning a real drive. See [the verification checks](REVIEW.md).

Date: 2026-12-11.
Repo: SeanShaffer88/PurgeonDiskGrowth, private.
State: complete project pushed to main at `db53c89`, read back verified.

## What was built

- A disk growth tool in Python, standard library only.
- Commands: `scan`, `compare`, `show`.
- `scan` writes a versioned snapshot in JSON.
- The write is atomic.

## Decisions

- Symlinks are never followed.
- A followed symlink can loop forever or leave the target tree.
- The snapshot format carries a version field.
- Old snapshots stay readable after format changes.

## Next time

- Keep snapshot writes atomic.
- A half-written snapshot is worse than no snapshot.
