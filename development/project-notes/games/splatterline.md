# Splatterline

Comparable Godot runtime baselines for the auto-battler.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Splatterline)

## Developer lessons

- Use one fixed seed, scene, AI plan, resolution and time budget for BuildBench comparisons. Require a match-complete event, child success and no timeout; never count startup/abort as a faster match.
- Keep the benchmarking run quiet and separate from normal play. Use the game's Godot/Forward+ requirements; results from a different renderer or run mode are not comparable without explicit qualification.
