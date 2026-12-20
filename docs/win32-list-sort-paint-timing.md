# Windows list sort paint timing

Use the [aitools list-sort paint probe and synthetic demo](https://github.com/SeanShaffer88/aitools/blob/main/tools/windows/measure-list-sort-paint.md). Both the source and usage live in aitools; there is no duplicated harness here.

Run against synthetic data on an interactive, disposable Windows desktop. Compare the same DPI, viewport, item count and machine load. The observer tests the changed and reversed first-row pixels after a synthetic header mouse click. It does not prove software correctness for all rows, physical monitor latency, or accessibility.

A slow end-to-end sample can include Windows input dispatch, desktop composition, and capture delay. Measure native order computation and paint separately to find the bottleneck, but do not use app-only timing to replace a visible-result requirement.
