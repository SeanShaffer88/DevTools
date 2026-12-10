# ForeverTrack

Gathering reminder behavior across game lifecycle.

[Project notes index](../README.md)

## Developer lessons

- **Candidate source behavior:** reminder-only configuration appeared supported in the reviewed v1.2.0 source; it is not the same as a live death/revival check.
- In the Forever client test enable reminder only, observe one collection, die/resurrect, then enter/leave an instance and collect again. Verify no reminders during blocked states and recovery on the next normal event. Do not attribute a BuffRadar warning to this addon without identifying the source.
