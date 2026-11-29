// Original MIT. Optional test instrumentation, absent unless explicitly compiled in.
// One owned effect instance and one control thread. No callback allocation or I/O.
#pragma once
#include <atomic>
#include <cstdint>
#include <cstring>
#include <windows.h>
#include "telemetry_api.h"

namespace devtools_telemetry {
constexpr unsigned capacity = 8192;
static_assert(std::atomic<uint32_t>::is_always_lock_free, "Callback counters must be lock free");
inline Row rows[capacity]{};
inline std::atomic<uint32_t> enabled{0}, writers{0}, count{0}, dropped{0}, instances{0};
inline std::atomic_flag control = ATOMIC_FLAG_INIT;
inline int64_t frequency = 0;
struct Control {
    bool held = !control.test_and_set(std::memory_order_acquire);
    ~Control() { if (held) control.clear(std::memory_order_release); }
};
// The host serializes process on its one effect. Concurrent/multi-instance
// recording is rejected and reported rather than racing a second writer.
struct Capture {
    bool entered = false, recording = false;
    Row row{};
    explicit Capture(UnityAudioEffectState* state, unsigned frames, int channels) {
        if (!enabled.load(std::memory_order_acquire)) return;
        const auto previous = writers.fetch_add(1, std::memory_order_acq_rel);
        entered = true;
        if (!enabled.load(std::memory_order_acquire)) return;
        if (previous || instances.load(std::memory_order_acquire) != 1) {
            dropped.fetch_add(1, std::memory_order_relaxed); return;
        }
        recording = true;
        row.frames = frames; row.channels = channels > 0 ? unsigned(channels) : 0;
        row.rate = state && state->structsize >= sizeof(*state) ? state->samplerate : 0;
        row.threadId = GetCurrentThreadId();
        LARGE_INTEGER now; QueryPerformanceCounter(&now); row.begin = now.QuadPart;
    }
    void finish(int result) {
        if (recording) {
            LARGE_INTEGER now; QueryPerformanceCounter(&now); row.end = now.QuadPart;
            row.result = uint32_t(result);
            const unsigned index = count.load(std::memory_order_relaxed);
            if (index < capacity) { rows[index] = row; count.store(index + 1, std::memory_order_release); }
            else dropped.fetch_add(1, std::memory_order_relaxed);
        }
        if (entered) { writers.fetch_sub(1, std::memory_order_release); entered = false; }
    }
    ~Capture() { if (entered) finish(UNITY_AUDIODSP_ERR_UNSUPPORTED); }
};
}

extern "C" UNITY_AUDIODSP_EXPORT_API int AUDIO_CALLING_CONVENTION
DevToolsTelemetryBegin(unsigned rowSize) {
    using namespace devtools_telemetry; Control guard;
    if (!guard.held || rowSize != sizeof(Row) || enabled.load(std::memory_order_acquire) ||
        writers.load(std::memory_order_acquire) || instances.load(std::memory_order_acquire) != 1) return 0;
    LARGE_INTEGER qpc; if (!QueryPerformanceFrequency(&qpc) || qpc.QuadPart <= 0) return 0;
    frequency = qpc.QuadPart;
    count.store(0, std::memory_order_relaxed); dropped.store(0, std::memory_order_relaxed);
    enabled.store(1, std::memory_order_release); return 1;
}
extern "C" UNITY_AUDIODSP_EXPORT_API int AUDIO_CALLING_CONVENTION
DevToolsTelemetryStop() {
    using namespace devtools_telemetry; Control guard;
    if (!guard.held) return 0;
    enabled.store(0, std::memory_order_release);
    return writers.load(std::memory_order_acquire) == 0 ? 1 : 0;
}
extern "C" UNITY_AUDIODSP_EXPORT_API int AUDIO_CALLING_CONVENTION
DevToolsTelemetryRead(devtools_telemetry::Row* destination, unsigned available,
                     devtools_telemetry::Summary* summary, unsigned summarySize) {
    using namespace devtools_telemetry; Control guard;
    if (!guard.held || !summary || summarySize != sizeof(Summary) || enabled.load(std::memory_order_acquire) ||
        writers.load(std::memory_order_acquire)) return -1;
    const unsigned total = count.load(std::memory_order_acquire);
    if (available < total || (total && !destination)) return -1;
    Summary value{sizeof(Summary), sizeof(Row), total, dropped.load(std::memory_order_acquire), frequency,
                  instances.load(std::memory_order_acquire), 0, 0, 0};
    if (total) std::memcpy(destination, rows, total * sizeof(Row));
    *summary = value; return int(total);
}
