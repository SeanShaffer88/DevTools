# SimAntics

Evidence-based ant-colony simulation on Android.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/SimAntics)

## Developer lessons

- The project is an observational landscape Godot app, not a win/lose strategy game. Preserve the one-way simulation observation contract when editing UI or progression. The README pins a Godot 4.7.2 Compatibility baseline; do not casually substitute Mobile or alter viewport/stretch assumptions.
- Build a seeded colony fixture and compare population/resource invariants across resume and long-running observation; qualify Android pause/resume, orientation and import/export using the actual supported renderer. This entry does not claim a new SimAntics bug or physical-phone test.
