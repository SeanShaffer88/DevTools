# Snipit

Screenshot capture, native UI, hotkey restoration, and OCR.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Snipit)

## Developer lessons

- **Hotkey ownership:** keyboard capture needs an exit path beyond a normal close. Current source changelog describes using Windows end-session messages and an uninstall restoration task. Exercise shutdown, forced close plus uninstall, and live upgrade reusing the exact package and an isolated profile. Check Print Screen restoration, not just exit code.
- **Portable layout:** a trailing path separator defeated the portable-folder detection in the documented regression. Normalize the executable directory, then prove a real App/Data layout and portable upgrade preserve settings, trust/key state, and a Data sentinel without host-profile writes.
- **OCR trap:** compilation and export checks can pass with a stub backend. Use a generated known-text screenshot and a missing-model case in the distributed Snipit/LensText integration. Keep portable text and models local; never treat an engine load as recognition.
- **Evidence:** first launch, warm launch, and physical-device behavior are different. Measure the actual package and report test machine, build, method and baseline rather than treating hosted numbers as the user's PC.
