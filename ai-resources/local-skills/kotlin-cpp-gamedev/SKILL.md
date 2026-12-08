---
name: kotlin-cpp-gamedev
description: Build native Kotlin + C++ games and Android/desktop game engines (Compose Canvas, libGDX, Vulkan/OpenGL ES, JNI/NDK, CMake x64) without Unity or Unreal.
---

# Kotlin + C++ Game Development

## Stack Contract
- Game dev languages/engines: **Kotlin + C++** (and Godot 4.x). Do **not** use Unity or Unreal.
- Desktop host & native builds: **Windows 11 x64** (`x64`, MSVC / Clang x64).

## Workflow
1. Read `kotlin/AGENTS.md` and `kotlin/manifest.json` (or `kotlin/ai-bundle.md`) for architecture, coroutines, Compose Canvas, libGDX, and Play release rules.
2. Keep the Kotlin/JNI/C++ boundary thin and explicit:
   - Pass flat typed buffers (`ByteBuffer` / direct buffers) across JNI; avoid per-frame object allocations on the render/physics loop.
   - Pin CMake and NDK versions in `build.gradle.kts` / `CMakePresets.json`.
3. Enforce memory and performance hygiene:
   - Compile C++ with warnings-as-errors (`/W4` or `-Wall -Wextra`) and run ASan/UBSan on Windows x64 test harnesses (`Invoke-NativeMemoryTest.ps1`).
   - Run `./gradlew testDebugUnitTest` and native `ctest` before finishing.
4. Keep signing keys, Play service accounts, and API keys outside the repo (environment variables or local untracked Gradle properties).
