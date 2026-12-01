# 3D-to-2D pipeline tools

Python tools for baking 3D assets into 2D sprite sheets for Godot, copied in full from their standalone repos on 2026-12-01. Each subfolder is a complete, self-contained copy (source, tests, examples, licence) of its repo at the time of the copy; the standalone repos remain the originals.

| Tool | What it does | Source repo |
| :--- | :--- | :--- |
| [anchor-pivot-alignment-utility](anchor-pivot-alignment-utility/) | Inspects rendered 2D sprite frames from 3D models and computes/normalizes feet/ground/center pivots across every animation frame so characters don't hop, sink, or drift between sheets in Godot | SeanShaffer88/Anchor-Pivot-Alignment-Utility |
| [impostor-billboard-bake-builder](impostor-billboard-bake-builder/) | Automates baking complex 3D props, foliage, or distant structures from Blender into octant/billboard sprite sheets or normal/depth-assisted 2D textures, with metadata for Godot 2D/3D hybrid scenes | SeanShaffer88/Impostor-Billboard-Bake-Builder |
| [3d-to-2d-diff-regressions-packer](3d-to-2d-diff-regressions-packer/) | Watches .blend sources and compares newly baked 2D sprite sheets against the previous build, highlighting changed frames, cropping shifts, or palette drift before overwriting the assets Godot scenes point to | SeanShaffer88/3D-to-2D-Diff-Regressions-Packer |

Start with each tool's own `README.md`. The Anchor Pivot and Packer tools ship runnable Python packages with test suites; the Impostor Billboard folder currently holds its README and licence (spec-stage repo).
