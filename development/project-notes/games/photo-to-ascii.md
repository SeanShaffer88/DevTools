# Photo-to-ASCII

Local Android photo conversion with a terminal-style animated reveal.

[Project notes index](../README.md)

## Developer lessons

- Start from one photo, a bounded grid and a legible before/after. Use source aspect ratio and character-cell height separately; a fixed square resize changes the silhouette. Brightness alone will not isolate a cluttered subject, so test with simple crop and contrast before adding heavy dependencies.
- Keep the animation an honest presentation of a computed result: batch erasures, show a small number of cursor refinements, Skip/Replay. Check text export spacing, local-only input and the real Android photo picker. This is co-build planning, not a shipped prototype.
