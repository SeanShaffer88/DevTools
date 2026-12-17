# TieredAssetOptimizer — developer notes

> **Review:** Treat flagged output above a tier limit as not qualified. See [the verification checks](REVIEW.md).

Date: 2026-12-11.
Repo: SeanShaffer88/TieredAssetOptimizer, private.
State: complete project pushed to main at `cf97a70`, read back verified.

## What was built

- An asset variant builder in Python, standard library only.
- Inputs: PNG and BMP textures, WAV audio, OBJ models.
- PNG and BMP use standard library codecs.
- Output: one variant set per named tier, plus custom tiers.
- Reports: `report.json` and `report.txt`.

## Safety

- The source file hash is verified unchanged after the run.
- The tool writes variants only.
- It never writes over a source.

## Traps

- The OBJ face cut is crude.
- The report flags it.
- A flagged crude step is safe.
- A silent crude step ships as a defect.

## Next time

- Keep the source-hash proof in every run.
- Flag weak steps in the report itself.
