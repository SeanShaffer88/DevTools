# SceneDependencyMap

Godot dependency visualization and ownership of unused-file claims.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/SceneDependencyMap)

## Developer lessons

- Distinguish a file with no incoming references from a disconnected cluster with internal links. Seed graph reachability with main scene and autoloads; treat addon tooling and references discovered only at runtime separately.
- A static graph can miss string-built paths and folder-driven loads. Report them as unknown, never automatically remove files from the graph finding. Check one cycle, one missing dependency and one fixture loaded dynamically before changing parser assumptions.
