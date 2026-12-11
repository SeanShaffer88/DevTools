# Dustwing — developer notes

> **Review:** Make sure saving does not replace an unreadable or newer save. See [the verification checks](REVIEW.md).

Date: 2026-12-11.
Repo: SeanShaffer88/Dustwing.
State: 0.3.0-prototype pushed to main at `ba7a239`, read back verified.

## What was built

- Persistence in `scripts/save_store.gd`.
- The save uses a versioned ConfigFile.
- A corrupt save loads fresh.
- A save from a future schema loads fresh.
- Generated audio in `scripts/sound_bank.gd`.
- The sound bank builds WAV data in code.
- The game ships no audio files.
- Haptics in `scripts/haptics.gd`.
- Controller support in `scripts/controller.gd`, with a 0.2 deadzone.
- A second room, the Nursery, through the bedroom doorway.

## Checks

- The extended headless suite passes.
- Device feel stays Unverified.
- No Android export was built.
- The shipped APK is still the older 0.2 build.
- Do not call the new code shipped to devices.

## Traps

- A save loader must survive bad data.
- A crash on a corrupt save loses the player.
- A fresh load loses only progress.
- Schema version first, content second.

## Next time

- Test the loader with a corrupt file and a future-version file.
- Keep generated audio in code until real assets exist.
