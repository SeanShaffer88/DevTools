# Native Android build evidence

A reusable handoff on build diagnostics, licensing, and privacy for native Android applications.

[Project notes index](../README.md)

## Developer lessons

- **Separate runner failures from source failures:** a GitHub Actions job with no assigned runner, no steps, and an empty log never reached Gradle. Do not report that as a Kotlin compile failure or keep rerunning it without a new hypothesis.
- **Measure memory before tuning Gradle:** in a 1.6 GiB cgroup, Gradle daemons were OOM-killed with both 2 GiB and 512 MiB heap settings. The reduced heap did not fix this environment. Do not commit sandbox-specific memory tuning as an app fix; restore standard defaults unless a real target environment proves otherwise.
- **State license boundaries exactly:** actions/checkout and actions/setup-java are MIT-licensed; Android Gradle Plugin, Kotlin, Gradle, and AndroidX are Apache-2.0. Apache-2.0 is permissive and MIT-compatible, but is not MIT-only. The Gradle Actions repository includes a proprietary component; avoid it when the required license is unclear.
- **Treat sleep stages as estimates:** accelerometer movement is not physiological stage measurement. Label heuristics clearly and verify overnight/background sensor behavior on a real device.
- **Disclose active-audio handling:** MediaRecorder writes temporary plaintext while capturing; encrypting clips after stop protects saved files but does not remove that active-recording exposure. Bound file size and duration, and give users a delete control.

## Verification limits

XML configuration parsed and direct Maven POM license metadata was checked. The Android build did not produce an APK: hosted jobs failed before runner assignment, and local Gradle daemons were OOM-killed. Source compilation, sensor lifecycle, reminder delivery, audio playback/encryption, and device behavior remain unverified.
