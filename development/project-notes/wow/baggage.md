# Baggage

WoW client compatibility and triage.

[Project notes index](../README.md)

## Developer lessons

- No pinned Baggage checkout or specific fixed regression is available in the reviewed evidence. Keep this as a compatibility handoff, not a release claim.
- When a Forever update lands, inspect the actual packaged TOC and imported APIs, then reproduce login, bag change, full/empty container and reload in that client. Record no impact when verified and unknown when the required build or client cannot be inspected; do not infer BuffRadar/Rummage compatibility applies here.
