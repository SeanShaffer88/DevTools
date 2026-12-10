# Triage

Offline addon logic checks and real-client limits.

[Project notes index](../README.md)

## Developer lessons

- The earlier work considered WoWUnit and a mocked Lua suite. Mock unit/health data and secure API errors; do not use the harness result as a substitute for the real client. WoWBench is not proof of compatibility with the target client.
- For party triage exercise group swap, gap/disconnect, death, protected-click restrictions and a reload in-game. Companion addon ideas were exploratory, not a reason to split a working architecture. No shipped build is claimed in this note.
