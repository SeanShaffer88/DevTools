# Verify screen-reader audio on Windows

First bind the result to the exact package and source revision. Use a disposable file in a test VM. Keep the test private. Use only the guest audio output; do not change the host volume or record the host microphone.

For an offline local WAV transcript, use [Read-AccessibilityAudio in aitools](https://github.com/SeanShaffer88/aitools/blob/main/tools/testing/Read-AccessibilityAudio.ps1) and its [guide](https://github.com/SeanShaffer88/aitools/blob/main/docs/READ-ACCESSIBILITY-AUDIO.md). Keep the clip and its hash with the local evidence. Do not add customer recordings to source control.

When VirtualBox's low audio profile created an invalid 8 kHz stream, explicitly configuring the disposable guest recording for 48 kHz, 16-bit stereo produced playable audio. This is a tested workaround for that guest, not a requirement for every VM. A Windows notification can interrupt the spoken output even though the screen reader's history includes it. Confirm key announcements by listening or get an independent hands-on check before closing the release gate.

