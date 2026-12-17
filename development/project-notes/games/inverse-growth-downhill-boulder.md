# Inverse-growth downhill boulder

Android prototype planning for a boulder that must fit the finish gate.

[Project notes index](../README.md)

## Developer lessons

- Size affects both the visible sphere and its collider; changing only the mesh breaks route readability. The finish threshold is constrained by width and height. Verify near-exact equality, too-wide and too-tall cases, and visual gate/UI agreement.
- Separate real debris growth, neutral friction changes and controlled shedding. Test one slope with two viable route options, touch and reset before extra levels. Verify the chosen Godot Android renderer actually corresponds to the export target. This is design prep, not a build.
