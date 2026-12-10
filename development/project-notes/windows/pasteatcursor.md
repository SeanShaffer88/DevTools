# PasteAtCursor

Same- and cross-volume copy/cut behavior.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/PasteAtCursor)

## Developer lessons

- **Staged output:** v1.1.0's engine stages copies before final names and cleans ordinary failure/cancel. Verify the packaged entry point, not just the file helper.
- **Cross-volume cut edge:** still test a batch with one omitted file, one valid copied file, and a collision. Confirm only sources with completed verified destinations are removed, cancellation retains remaining originals, and no temporary files are treated as final output.
