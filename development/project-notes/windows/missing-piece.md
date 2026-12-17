# Missing Piece

Evidence integrity, revisions, and portable Windows packaging.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/MissingPiece)

## Developer lessons

- **Preserve evidence:** v0.2 reads v0.1 cases, records edits as revisions, validates evidence, and repairs only with a recoverable backup. Exercise contradiction and changed/missing attachment cases with invented evidence; never use a personal case as a shared fixture.
- **Packaging trap:** portable distribution needs the whole extracted folder, including `_internal`, and distinct desktop/executable CLI surfaces use the same case engine. The v0.2.0 handoff recorded 34 passing tests on Python 3.11/3.14 and uploaded artifact parity; manual mouse and screen-reader behavior were not certified.
