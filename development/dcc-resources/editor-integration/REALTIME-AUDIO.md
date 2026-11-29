# Unity Hardware Output And Realtime DSP

Original MIT test resources, licensed by [development/LICENSE](../../LICENSE).
This gate exercises the original gain module and Mixer in a normal Windows x64
Unity 6000.6 player. It is separate from the frame-driven `AudioRenderer` gate,
which intentionally suppresses hardware playback. It does not change a user's
default device, volume, mute, device format, services or audio enhancements.

## Run The Gate

Read each script's help first. Use new external roots and explicit existing tools.
No editor, SDK, package, account activation or license acceptance is installed.

```powershell
./development/samples/Build-DccResources.ps1 -WorkRoot C:/tmp/dcc-audio-pack-new
./development/dcc-resources/editor-integration/audio-platform/Build.ps1 `
  -ZigPath 'C:/path/to/saved/zig.exe' -Destination C:/tmp/audio-platform-new
C:/tmp/audio-platform-new/audio-platform.exe --probe --result C:/tmp/audio-probe-new.json
./development/samples/Test-UnityAudio.ps1 `
  -WorkRoot C:/tmp/unity-audio-new `
  -PackedResourcesPath C:/tmp/dcc-audio-pack-new/outputs `
  -UnityPath 'C:/Program Files/Unity/Hub/Editor/6000.6.11f1/Editor/Unity.exe' `
  -PlatformExecutable C:/tmp/audio-platform-new/audio-platform.exe `
  -EndpointId 'EXACT_ACTIVE_HARDWARE_ENDPOINT_ID_FROM_PROBE' `
  -Repeat 3 -AllowHostActions
```

An existing output root, reparse/overlapping paths, wrong packed hash, stale nonce,
truncated output, missing report, timeout or bad device evidence is rejected.
Device absence/mute/zero volume is unavailable; the runner never unmutes or raises
volume. The platform helper's selected endpoint must match the owned player PID's
active audio session. Per-session meters and inactive-session cleanup are checked.

Each player can emit an approximately eleven-second quiet 997 Hz AC fixture.
Peak source amplitude is 0.01 at gain 1 and at most 0.02 at gain 2, with 100 ms
raised-cosine fades and silence between phases. The helper captures only that
owned process tree through Windows process-loopback activation. No microphone or
system-mix fallback exists. Samples remain in RAM; only aggregate signal metrics,
process identity, device state and timing data are written. Stable windows exclude
warmup/fades. Tone presence, quiet window, finite/bounded samples and a gain ratio
between 1.85 and 2.15 are required. See the platform helper's own README/contract.

The start marker uses explicit Win32 `QueryPerformanceCounter`: Unity Mono's
`Stopwatch.GetTimestamp` can have a process-relative epoch and cannot identify an
absolute WASAPI packet timestamp. Only a fresh nonce and matching clock domain
can associate the capture windows with this player. Native process times and
memory counters are recorded on the main thread as context, not callback latency.

## Callback Measurement Contract

`DEVTOOLS_AUDIO_TELEMETRY=1` builds a distinct instrumented DLL from the same
canonical `gain.cpp`. Its actual exported ABI and normal numerical behavior are
tested from `unity-native-gain-instrumented.zip`. The regular package is compiled
without this define and is checked to contain none of the telemetry exports.
No alternate gain algorithm is substituted for performance measurement.

Instrumentation uses preallocated 8,192-row storage and compile-time-verified
lock-free counters. The callback records QPC around its canonical DSP core, buffer metadata,
result and thread ID. It does not allocate, lock, format logs, write files or use
the network. Exactly one effect instance and one control thread are supported.
Begin rejects an already active measurement or multiple instances. Stop disables
recording; read rejects any in-flight writer. Release/acquire publication and
explicit writer exclusion protect rows; overflow or concurrent writer activity
invalidates the measurement. Snapshot callers must provide valid writable storage.
The public native ABI is `original/unity/native-gain/telemetry_api.h`.

After at least one additional second of warmup, every run requires at least 256
callbacks spanning five seconds, zero callback errors, zero dropped rows and zero
callbacks taking a full buffer period. Nearest-rank p99 must be below 10% and max
below 50% of each callback's actual `frames/sampleRate` period. These budgets are
declared before execution, not fitted to results. Median/p95/p99/max durations,
buffer frames/count, sample rate, CPU time and memory context are retained.
The measured span includes QPC observer cost but excludes the entry enable/instance
checks, metadata collection and the post-span ring publication/writer decrement.
Budgets apply to that DSP core span, not complete instrumented callback latency.
No claim of sub-microsecond capture or uninstrumented latency follows. Native tests cover overflow, short capacities,
disable/read lifecycle, concurrent stop/read and invalid concurrent writers.

## Evidence And Limits

The earlier automated qualification covered Unity 6000.6.11f1, Windows x64 Mono,
the original Built-in scene and one gain effect on a selected NVIDIA HDMI render
endpoint. Separate receipts record
the packed DLL identity, real session binding, signal ratio, immutable device
volume/mute/default state and each repeated run's callback budgets. No performance
optimization is needed when the declared budgets already pass.

Digital process capture plus an active hardware endpoint session proves the
application's render path and measured DSP work. It does not prove human audibility,
cable/transducer operation, acoustic round-trip latency, physical hardware underruns,
every device/driver, long soaks, competing loads or hard realtime scheduling.
Packet discontinuities, callback cadence and processing duration are distinct
observations. These trusted host applications can use vendor licensing services,
OS graphics caches and local IPC outside the disposable root; network access is
not OS-blocked, and no global cleanup is attempted.

## Observation — 2026-11-29

The user stated: "I heard the tone." This records human-confirmed physical
audibility for one Soundcore Boom 2 playback of the Unity 6000.6.11f1 Windows x64
sample. It is a user report, not automated, calibrated or broad device certification.
It is separate from the earlier NVIDIA HDMI digital-path and DSP-core evidence.

Acoustic latency is on hold, with no active ETA and no accepted estimate. The
bounded attempt failed signal correlation, and volume changed during the attempt.
Resuming requires an independent microphone and a controlled physical
playback/recording setup.

Official interfaces: [process-only loopback](https://learn.microsoft.com/en-us/samples/microsoft/windows-classic-samples/applicationloopbackaudio-sample/),
[audio session PID](https://learn.microsoft.com/en-us/windows/win32/api/audiopolicy/nf-audiopolicy-iaudiosessioncontrol2-getprocessid),
[Unity DSP buffer](https://docs.unity3d.com/6000.6/Documentation/ScriptReference/AudioSettings.GetDSPBufferSize.html),
[scheduled playback](https://docs.unity3d.com/6000.6/Documentation/ScriptReference/AudioSource.PlayScheduled.html).
