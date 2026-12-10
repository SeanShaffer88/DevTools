# Paradox

Record/replay boundaries and private trace contents.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Paradox)

## Developer lessons

- The current general harness compares process standard I/O; full replay needs explicit app instrumentation. A match does not establish a deterministic GUI session or replay of hidden program state.
- The v0.1.1 inspection command reports event metadata without printing recorded data. Use benign synthetic commands in tests, keep raw captures local, and compare bounded streams without running the recorded command when inspection is requested.
