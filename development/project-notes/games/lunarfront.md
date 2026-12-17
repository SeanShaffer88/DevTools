# LunarFront

Android runtime verification patterns captured through DevTools.

[Project notes index](../README.md)

## Developer lessons

- **Version-dependent evidence:** tool work through LunarFront had to handle newer FrameTimeline and top-resumed-activity output. Verify the event source and app ownership, not just that a metric appeared or a package string matched somewhere in output.
- Use headless parser fixtures for older and current Android output plus a separate explicit serial/device scenario. Do not call template tests a game performance/Android certification; no currently published artifact was verified for this entry.
