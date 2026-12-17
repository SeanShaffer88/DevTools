# VelveTires

Quiet browser/portable cruise and sustained runtime checks.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/VelveTires)

## Developer lessons

- **Protect the point of the prototype:** no timer, crash scoring, traffic or finish requirement. Do not turn the drive into a conventional racing loop while changing controls or geometry.
- **Qualification:** the recorded beta qualification ties generated and source payloads to a runtime commit and reports a roughly ten-minute actual Chrome cruise plus automated cases. Re-run sustained checks after changes to road generation, pause/visibility, frame pacing or audio; short load-only checks miss long-run loops.
- **Handoff:** use the repository's beta evidence/readiness docs as the canonical acceptance record, and test shipped portable/source parity rather than only developing against the source URL.
