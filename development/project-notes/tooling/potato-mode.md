# potato-mode

Resource caps and reliable cross-platform reports.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/potato-mode)

## Developer lessons

- **Misreported enforcement:** v0.1.3 addressed a false Linux cgroup report. Test real cgroup capability failure and fallback separately; read JSON warnings rather than assuming the requested cap was set.
- **Comparable benchmarks:** a process address-space fallback does not enforce the same budget as a process-tree cgroup. Use like methods, exact runtime/runner and a successful workload for before/after comparisons.
