# IsoFoundry

Image parser bounds, USB safety, and release labels.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/IsoFoundry)

## Developer lessons

- **Robustness issue:** the v1.0.1 changelog records checking a CHD's claimed hunk-map size before allocation. Treat image files as untrusted, bound offsets/counts, and verify an ordinary image still opens.
- **Preview is a contract:** read-only mount/search plans are not execution; reject unsupported backup/restore previews rather than doing the work. Before touching physical media require the exact disk identity and explicit authorization; test safe image-file fixtures first.
- **Publishing evidence:** a version heading in main is not a released asset. Verify the actual tag, binary and hash. A hash confirms bytes, not that a USB will boot on a user's firmware.
