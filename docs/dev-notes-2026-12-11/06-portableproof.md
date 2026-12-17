# PortableProof — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/PortableProof, private.
State: complete project pushed to main at `6960225`, read back verified.

## What was built

- A snapshot and diff tool in Python, standard library only.
- It snapshots a folder and an exported `.reg` file.
- It diffs two snapshots.
- Exit codes: 0, 2, 3.
- Exit 3 means differences found.

## Decisions

- The tool never reads the live registry.
- It reads exported `.reg` files only.
- A live registry read would need admin rights and would risk the machine.
- The export route proves the same point with no risk.

## Next time

- Keep the live registry out of scope.
- Prove portability from exports and folder state.
