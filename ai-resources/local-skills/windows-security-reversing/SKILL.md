---
name: windows-security-reversing
description: Perform bounded, safe static and dynamic analysis of Windows x64 PE/DLL binaries, memory safety, and private-data exposure using DevTools guardrails.
---

# Windows x64 Security & Binary Analysis

## Safety Boundaries
- **Never execute untrusted binaries** during inspection. Start with read-only static metadata, PE headers, imports/exports, and hashes.
- Use `Compare-ManagedApi.ps1 -TrustMetadata` only for bounded metadata inspection; never load untrusted assemblies into the host process.
- Keep `Find-PrivateData.ps1` strictly inside the selected project directory; never scan user home or credential directories.

## Workflow
1. Capture SHA-256 hashes and PE/DLL architecture first (verify `x64` / `AMD64`, subsystem, imports, Authenticode status).
2. For source-available C/C++ or Rust code on Windows 11 x64:
   - Run static analysis (`semgrep`, `clang-tidy`, `cargo clippy`, `cargo audit`).
   - Run ASan/UBSan builds via explicit trusted manifests (`Invoke-NativeMemoryTest.ps1`).
   - Run bounded fuzzing only on acknowledged trusted harnesses (`Invoke-ParserFuzz.ps1`).
3. For binary reverse engineering, pair static disassemblers/decompilers (Ghidra MCP / radare2 / x64dbg) with explicit read-only goals and document verified addresses/symbols separately from hypotheses.
4. Redact any discovered tokens, keys, or PII before writing reports or logs.
