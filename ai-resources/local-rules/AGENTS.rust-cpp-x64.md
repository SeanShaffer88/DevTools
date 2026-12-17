# Rust and C/C++ Windows x64 Rules

- Target Windows 11 x64 only; use `x86_64-pc-windows-msvc`, MSVC x64, or another explicitly approved x64 toolchain. Do not add ARM64 targets.
- Pin compiler, SDK, Rust toolchain, and dependency versions when the repository already has a versioning mechanism.
- Enable warnings and treat new warnings as defects. Keep unsafe Rust and raw-pointer C/C++ code narrowly scoped and documented.
- Validate ownership, bounds, integer conversions, and error paths. Avoid unchecked parsing and unbounded allocation.
- Run the project's tests and static analyzers. Use sanitizers or fuzzing only with trusted, bounded harnesses.
- Do not execute untrusted binaries or load untrusted DLLs. Inspect them with bounded read-only tools.
