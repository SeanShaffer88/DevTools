# Cross-platform telemetry checks

## Developer lessons

- **Scope and evidence:** Python telemetry CLI; Linux x64 ephemeral workspace, 2026-12. Twelve unit tests and an idle/build smoke run passed locally. Linux exposed CPU use, load and clock speed; no temperature sensor was available. Windows/macOS CI and physical Windows 11 readings were not yet verified when this note was written.
- **Symptom:** CPU utilization depended on Linux-only `/proc/stat`; Ctrl+C could discard an active recording; comparison output did not identify workload labels or explain correlation limits.
- **Cause:** The sampler had one OS-specific counter source and persisted session files only after the sampling loop completed.
- **Fix or current decision:** Use Windows system-time counters and macOS `sysctl kern.cp_time`; save a partial session on interruption; retain workload labels and warn when labels are missing or differ. Keep unavailable sensor values null/blank.
- **Regression check:** Run `python -m unittest discover -s tests -v` and the cross-platform smoke harness on x64 Linux, Windows and Intel macOS. Each smoke artifact records OS/architecture, availability and idle/build sessions. Physical Windows 11 sensor availability still needs a machine-specific `info` and recording run.
- **Trap or follow-up:** A successful CPU reader does not imply temperature or clock sensors exist; a workload label is not proof that two runs were identical, and correlation is not causation.
