# PublishPilot

Text publishing preflight and read-back verification.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/PublishPilot)

## Developer lessons

- **Observed text-publish traps:** byte order, CRLF, shell size limits, workflow-write scopes and binary data disguised as text are independent of Git success. Preview exact paths/modes and hashes, make unsupported inputs explicit, and validate read-back before claiming landed content.
- **Do not reuse text-only transport for binaries.** Respect connector approval/permissions. Do not reissue an ambiguous publish before reading the destination; an existing commit can already be present.
