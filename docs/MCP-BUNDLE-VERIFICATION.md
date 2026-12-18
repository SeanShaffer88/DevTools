# Verify an MCP bundle as shipped

An installer smoke test does not prove that a published MCP bundle can discover or run its tools. Use the exact staged bundle and an expected executable hash read from the matching installer. Compare the bundle and payload independently before launching the server.

The [aitools MCP-bundle check](https://github.com/SeanShaffer88/aitools/pull/87) is a runnable Windows 11 x64 example for CtxDrop, not a second copy of the code. Its dry run only checks identity; the live check starts a trusted portable server, calls tools over stdio, and uses synthetic files.

**Verified case:** The [CtxDrop 1.1.0 stage](https://github.com/SeanShaffer88/CtxDrop/actions/runs/50397945158) passed listing and running TXT to Markdown, RTF, and DOCX, including Unicode, tabs, mixed inputs, and filename collisions. The app payload matched the staged per-user MSI. This does not qualify Office pagination, actual installer behavior, other MCP clients, or a different package hash. Run and record every other release check separately.
