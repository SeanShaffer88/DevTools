# Test Plan

Record commit, OS/architecture, tool hashes, arguments, timeout and exact evidence paths. Use a new owned work root.

| Scenario | Assertion | Evidence |
| --- | --- | --- |
| Valid input | Expected result and schema | Exit code and result JSON |
| Invalid input | Rejection without partial commit | Error and before/after state |
| Cancellation | Owned child tree exits, temporary files cleaned | Process and cleanup evidence |
| Recovery | Previous committed data survives interruption | Original and restored hashes |
| Offline | Network denied at process boundary during actual build/run | Token/capability evidence |
| Compatibility | Repeat declared supported targets | Per-target observed results |

Fixtures are inputs, not proof tests ran. Report skipped, unknown and unsupported separately. Never commit private dumps or credentials.

For a JUnit XML report, use the [aitools JUnit evidence checker](https://github.com/SeanShaffer88/aitools/blob/main/docs/JUNIT-EVIDENCE.md) to check that required cases passed. It does not run tests or prove the source build, device, or date.
