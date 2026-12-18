# RustUn — Tauri foundation lessons

## Scope and evidence

- Scope: initial Windows x64 Tauri scaffold, foundation branch commit a23d85f.
- Evidence date: 2026-12-18.
- This pass verified source structure, a locked dependency graph, and pure model tests. It did not run the desktop app on Windows, measure release size, or measure startup time.
- The available development compiler was Rust 1.88. Tauri 2.13.1's upstream manifest requires Rust 1.92.

## Symptom

- The repository started with only a minimal README, so no app behavior or build baseline existed.
- A successful lockfile resolution could be mistaken for proof that the app builds or launches.

## Cause

- The foundation scaffold was created before a Windows x64 checkout was available for native build and launch checks.
- Tauri's declared minimum compiler version is newer than the development environment's default Rust toolchain.

## Fix or current decision

- Pin Tauri 2.13.1 and tauri-build 2.8.1, generate Cargo.lock, and keep the first frontend static.
- Keep the initial app list explicit: it says no scan has run rather than implying that no installed apps exist.
- Defer discovery and every system-changing action until their separate Rust-side implementation and safety checks exist.

## Regression check

- rustc --test src-tauri/src/app_model.rs: 3 passed.
- cargo metadata --no-deps --format-version 1: passed; Cargo.lock resolved 377 packages.
- Windows app build/launch, package size, startup time, and registry behavior: Unverified.
- Direct dependency licenses were checked; the transitive license audit remains pending.

## Trap or follow-up

Do not treat lockfile generation or model tests as proof of a Windows app build. Use Rust 1.92+ on Windows 11 x64, verify the app launches, then record release size and startup before expanding discovery.