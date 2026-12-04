# Reusable System Snapshot Comparison Notes

Status: engineering notes from StateLens development. Retain individual verification limits when reusing these techniques. This document is not a certificate for a VM, installer or portable package.

## Presence Depends On Coverage

A missing record can support Added/Removed only when both snapshots cover the same scope completely. Changed registry views, roots, exclusions, provider versions or hash modes need compatibility handling. Incomplete coverage should produce Unknown presence changes. Keep readable matched property differences available with coverage warnings.

An independent copied-source mutation changed the complete-coverage condition from AND to OR. The previously passing 21-check regression runner then failed the specific partial-coverage check. The application source remained unchanged. This demonstrates sensitivity of that regression test, not a project-wide mutation score.

## Registry Identity And JSON Semantics

Registry value names can contain backslashes. Build record identities from unambiguous tuples of hive, registry view, key path, key/value record kind and value name. Concatenating path fragments and marker text can cause collisions. Preserve default value names, unexpanded strings, binary data and integer widths.

Compare typed JSON values semantically. Raw serialized text can differ only because of Unicode escaping, whitespace or object representation. Test semantically equal imported values as well as generated snapshots.

## Bound Work Before Saving

Bound aggregate record payload and diagnostics during capture. A per-value size limit multiplied by many records can exhaust memory before a final snapshot-size check. Use independent count, byte, depth, hashing and time limits. A cooperative token cannot interrupt every blocked native/COM call; document that limitation.

Exclude the application's own data storage. Check reparse ancestors as well as the supplied leaf path. Path checks still have concurrent-mutation races; do not claim hostile-tree containment without stronger handle-based guarantees.

## Developer And AI Interfaces

Keep capture/comparison canonical and share it across GUI, CLI and MCP. Keep Windows adapters separate from reusable records and comparison logic. Verify a packaged library using an independent consumer rather than referencing the original project source.

Use JSON-only stdout for CLI automation and newline-delimited JSON-RPC-only stdout for MCP stdio. Bound UTF-8 input and serialized output bytes, not just characters or record counts. Test malformed protocol field types, notifications, string/numeric IDs, initialization, asynchronous captures and EOF. The local AI host may send returned values to a remote model even if the tool itself never uses the network.

## VM Workflows Have Separate Evidence

Bundle generation, VM readiness, reviewed action planning, actual guest execution and successful lifecycle qualification are different outcomes. Neither a generated WSB file nor a mocked adapter establishes working VM isolation. Use exact VM/checkpoint GUIDs, reviewed plans and explicit local approval for control actions. A local approval method must not be exposed as another model-callable MCP tool.

## Sources And Provenance

Original implementation and regression work: StateLens, local development version 0.1.0-alpha.1, Windows x64, .NET SDK 10.0.404. The independent Core consumer and initial 21-check runner passed; live HKCU mutation testing was blocked by execution-environment permissions. The public HKLM UTC typed read passed. Later VM/package/UI results must be read from the final StateLens verification report rather than inferred here.

- [MCP stdio transport](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)
- [MCP tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
- [Registry typed reads](https://learn.microsoft.com/dotnet/api/microsoft.win32.registrykey.getvalue)
- [Windows Sandbox configuration](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file)

These original notes may be retained in DevTools locally. Do not include raw snapshots, environment values, task definitions, captured registry data, credentials or private test logs in a shared knowledge library.
