# Godot-AssetCheck

Godot import evidence, bounded preflight and CI.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Godot-AssetCheck)

## Developer lessons

- v1.0.0 documents Godot 4.3 minimum, JSON format and pre-export checking. Handle `uid:` and `res://` consistently, and distinguish a cache/import prerequisite from a broken raw source reference.
- Start with a disposable test fixture plus one known bad import; explicitly opt in to import when it would write caches. Asset checks do not prove Android render quality, ownership or licensing; verify clean import and export separately.
