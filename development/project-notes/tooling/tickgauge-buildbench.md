# TickGauge (BuildBench)

Process benchmarks and trustworthy baseline records.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/TickGauge)

## Developer lessons

- **Baseline trap:** reviewed v0.1.0 source could save a run as a baseline despite child failure, emit extra text on a JSON command, and drain child pipes too late. Build qualification did not test the portable process on Windows. Recheck current source before assessing these findings.
- **Test:** first use a short controlled workload, known exit status, expected completion marker and timeout. Concurrently drain stdout/stderr; a failed, interrupted or incomplete run cannot replace baseline. Verify stable JSON separately from human text.
