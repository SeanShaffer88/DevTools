# Windows 11 x64 Rules

- Support Windows 11 x64. Do not add ARM64 build targets, installers, or CI matrix entries.
- Use explicit x64 targets such as `win-x64`, `x64`, or `AMD64`; verify produced binaries rather than assuming the host architecture.
- Prefer PowerShell 7 and documented Windows APIs. Do not elevate automatically or change global machine settings without authorization.
- Keep secrets out of source, logs, command-line arguments, and generated configuration. Read secret values only through approved secret storage.
- Use bounded, project-scoped inspection. Never scan credential stores or execute untrusted binaries.
- Before release, verify tests, architecture, package contents, and checksums; do not sign, publish, or release without approval.
