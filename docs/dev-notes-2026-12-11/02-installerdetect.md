# InstallerDetect — developer notes

> **Review:** Treat an extension or shared file signature as a clue, not proof of an installer type. See [the verification checks](REVIEW.md).

Date: 2026-12-11.
Repo: SeanShaffer88/InstallerDetect, private.
State: complete project pushed to main at `248ef86`, read back verified.

## What was built

- An installer type detector in Python, standard library only.
- It reads file signatures and PE markers.
- It detects MSI, MSIX, NSIS, Inno, Squirrel, InstallShield, WiX, NuGet, PE files, and archives.
- Commands: `detect` and `scan`.
- The tool never runs the target file.

## Traps

- A packed installer can hide its inner type.
- A packed file may report as a plain PE file.
- That result is honest.
- Do not guess a deeper type without proof in the bytes.

## Next time

- Detection stays passive.
- Never execute a sample to learn its type.
