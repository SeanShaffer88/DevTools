# Feelprint

Video comparison calibration and source-pixel evidence.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Feelprint)

## Developer lessons

- **Previously fixed in a local validation branch:** stale frame marks, calibration across different frames, portrait panel sizing and playback labels. Map displayed positions to source pixels at each scale, and attach marks to exact frame timestamps rather than reusing stale alignment.
- **Evidence:** the real-footage experiment recovered a known 0.2-second shift and scaled travel against a transformed control. It was not an independent second build comparison. Five core tests and browser suites passed in that run; do not claim that the control and the source were separate games or publish their footage.
- **Tool fit:** use VideoToFrames for display-order images but obtain presentation timestamps separately for variable frame rate. Private fixtures, screenshots and the draft branch should stay local unless authorized.
