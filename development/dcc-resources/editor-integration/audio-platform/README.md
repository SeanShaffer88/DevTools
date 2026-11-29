# Windows Process Audio Probe

Original MIT DevTools module. Its only runtime dependencies are Windows COM and
WASAPI. The saved Zig toolchain supplies the build headers/libraries; none of
those headers or Windows binaries are copied into this directory. The canonical
[original MIT license](../../original/LICENSE) applies to these authored sources.

`audio_probe.cpp` owns read-only endpoint/session adapters. `capture.inc` owns
the process-isolated capture lifecycle. `signal_metrics.h` owns bounded signal
metrics and is independently consumed by `test_signal.cpp`. No import starts
audio, installs a device, changes settings or runs a service.

## Build and Read-Only Discovery

Read `Get-Help ./Build.ps1 -Full`, then use an existing trusted Zig 0.17.1 and a
new absolute output directory:

```powershell
./Build.ps1 -ZigPath C:/tools/zig/zig.exe -Destination C:/tmp/audio-helper-new
C:/tmp/audio-helper-new/audio-platform.exe --probe --result C:/tmp/endpoints-new.json
```

The build receipt retains the exact source/compiler/helper hashes, command exits
and logs. Discovery reports active rendering endpoint IDs, the current default,
read-only volume/mute and device-interface/form-factor evidence. The
`hardwareCandidate` classification excludes known virtual labels and requires a
nonempty device-interface name with a physical render form factor. This heuristic
is evidence to reconcile with the actual driver/device inventory; it does not
certify hardware solely from a name.

## Owned Playback Capture

Use the parent `Test-UnityAudio.ps1` runner rather than manually selecting arbitrary
processes. Its exact player PID, full executable path, creation FILETIME and fresh
nonce are required by the native helper:

```text
audio-platform.exe --capture --pid OWNED_PID --image ABSOLUTE_PLAYER_EXE
  --created CREATION_FILETIME_UTC --endpoint EXPLICIT_ACTIVE_RENDER_ID
  --nonce FRESH_NONCE --ready NEW_READY_FILE --start NEW_START_JSON
  --result NEW_METRICS_JSON --seconds 13
```

The helper retains a query/synchronization handle to that exact process, validates
its creation time and canonical image path, and rejects PID/image mismatches before
activation. It uses only `VAD\Process_Loopback` with
`ActivationProcessLoopback`/include-target-process-tree. It never falls back to
system-mix loopback or a capture/microphone endpoint. This process-filtered API is
endpoint-independent, so a second read-only check requires an active session with
the same PID and a nonzero session meter on the explicitly selected hardware
endpoint. Master volume/mute/default endpoint are read before and after, never set.

After capture starts, an atomic ready file releases the owned player. Its atomic
start JSON contains the nonce and Windows QPC frequency/ticks. The player emits
the original bounded 997 Hz test fixture; steady windows at 1.8–4.8 and 6.8–9.8
seconds measure the gain change. An initial quiet window is checked independently.
The helper checks finite samples, target/off-target frequency projection, RMS,
peak bounds, sufficient samples and a gain ratio of 1.85–2.15. Packets are consumed
event-by-event into fixed-size aggregate bins in memory. Raw PCM/WAV is never
written. The JSON retains only aggregate signal/device/session metrics.

Completion requires the owned process to exit, its selected-endpoint session to
be inactive/expired or absent, and the endpoint/default/mute/volume to remain
unchanged. Concurrent user/device changes invalidate the result; the helper does
not undo them. Event handles, COM references and packet buffers use bounded
lifetimes, including activation and failure paths.

## Limits

The process-only API requires a supporting Windows build (qualified host: Windows
11 build 26300). Capture requests explicit 48 kHz, stereo IEEE float and is bounded
to 12–20 seconds plus a two-second exit wait. Unsupported activation, routing,
format, unavailable/muted hardware or a missing handshake is a failure/unavailable
condition, never synthetic playback proof. The runner supplies outer process/job
timeouts.

Per-process loopback plus an active session/meter establishes the digital render
path to the selected device. It does not establish physical speaker audibility,
cables/transducers, acoustic latency, hardware underrun counts or universal device
compatibility. WASAPI discontinuity/timestamp flags are reported separately from
DSP timing. No Windows default device, volume, mute, enhancements or service is
modified, and no microphone or unrelated application audio is recorded.

Official interfaces: [process loopback](https://learn.microsoft.com/en-us/samples/microsoft/windows-classic-samples/applicationloopbackaudio-sample/),
[MMDevice](https://learn.microsoft.com/en-us/windows/win32/coreaudio/mmdevice-api),
[capture packets](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudiocaptureclient-getbuffer),
[session identity](https://learn.microsoft.com/en-us/windows/win32/api/audiopolicy/nf-audiopolicy-iaudiosessioncontrol2-getprocessid),
and [meter information](https://learn.microsoft.com/en-us/windows/win32/api/endpointvolume/nn-endpointvolume-iaudiometerinformation).
