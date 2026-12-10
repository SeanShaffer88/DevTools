# TextSwell

Deterministic large-file fixtures with explicit disk safety.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/TextSwell)

## Developer lessons

- v0.3.4 corrected unbuffered file length at partial sectors and zero bytes; v0.3.5 adds non-writing preview and max size. Seed, content profile and length are part of the fixture identity. The historical asynchronous writer was reverted; reintroduce it only with real parity and measurements.
- Keep fixtures small by default, fail when max size would be exceeded, and protect existing targets. Confirm output bytes/hash, exact length and no file created from preview before using it with an editor benchmark.
