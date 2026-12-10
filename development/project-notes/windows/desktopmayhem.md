# DesktopMayhem

Historical Windows performance work; baseline should be recovered before tuning.

[Project notes index](../README.md)

## Developer lessons

- Work was scoped to the real screenshot/effect path rather than indiscriminate optimization. No archived before/after numbers were recovered in this pass. Reuse a fixed resolution and effect sequence, capture the same wall time/frame times, then compare a single bottleneck change.
- Be cautious around foreground effects: keep the desktop restore/escape path available and test in a disposable session, not on an active workstation. Do not claim a win without a captured baseline and successful completion of the exact workload.
