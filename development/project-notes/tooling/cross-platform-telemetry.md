# Cross-platform telemetry checks

## Developer lessons

- **Scope and evidence:** Python telemetry CLI; Linux x64 ephemeral workspace, 2026-12. Twelve unit tests and the idle/build smoke passed locally. The x64 Linux, Windows Server 2025, and Intel macOS GitHub runner jobs then passed both the unit suite and smoke capture. Physical Windows 11 hardware was not tested.
- **Symptom:** CPU utilization initially depended on Linux-only `/proc/stat`; Ctrl+C could discard a session; comparisons did not identify workload labels or explain correlation limits. Cross-OS CI also exposed Linux fixture tests that were not isolated from native platform readers, and the Intel Mac runner did not expose `kern.cp_time`.
- **Cause:** Sampling used a Linux-only source, fake `/proc` tests followed the host OS dispatch, and the first macOS implementation assumed a sysctl key the runner did not provide.
- **Fix or current decision:** Add Windows system-time counters and macOS Mach CPU counters; save partial sessions on interruption; retain workload labels and warn when labels differ or are absent. Pin Linux fixture tests to the Linux reader. Keep unavailable sensor values null/blank.
- **Regression check:** `python -m unittest discover -s tests -v` passed on all three x64 CI runners. The idle/build smoke passed on Linux, Windows Server 2025 and Intel macOS; each artifact records availability and actual samples. Windows 11 hardware still needs its own `info` and recording run.
- **Trap or follow-up:** GitHub Windows Server is not physical Windows 11; hosted runners may lack temperature and clock sensors. A workload label cannot prove two runs match, and correlation is not causation.
