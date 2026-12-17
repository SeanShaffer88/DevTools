# VeloEdit

Large files, streaming edits, and Windows installer identity.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/VeloEdit)

## Developer lessons

- v1.1.4 added headless encoding/size inspection and replace-to-new-copy, without modifying the source. Test sparse/large fixtures for bounded memory, text needles spanning block boundaries and write interruptions. Keep physical-disk throughput results separate from cache-warm measurements.
- The MSI history calls out explicitly x64 components and neutral published identity. Treat architecture metadata, exact installed version and upgrade identity as different tests; do not recast neutral component GUIDs just to satisfy one build.
