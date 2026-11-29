// Original MIT gain effect. Exact MIT Unity AudioPluginInterface.h required.
// Host owns callback ordering/lifetime and valid buffers of length*channels floats.
// Source: https://docs.unity3d.com/6000.0/Documentation/Manual/AudioMixerNativeAudioPlugin.html
#include <windows.h>
#include <atomic>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <new>
#include "AudioPluginInterface.h"
#ifdef DEVTOOLS_AUDIO_TELEMETRY
#include "telemetry.h"
#endif

namespace {
struct Data { std::atomic<float> gain{1.0f}; };
static_assert(std::atomic<float>::is_always_lock_free, "Realtime parameter must be lock-free");
constexpr unsigned maxFrames = 65536;
constexpr int maxChannels = 32;
// Measured Unity 6000.6 host API is 1.4.2 with this same 80-byte state.
// SDK 1.4.3 adds an ambisonic flag; flags=0 below does not require that feature.
constexpr unsigned minimumHostApi = 0x010402;
Data* data(UnityAudioEffectState* s) {
    return s && s->structsize >= sizeof(UnityAudioEffectState) ? static_cast<Data*>(s->effectdata) : nullptr;
}
int UNITY_AUDIODSP_CALLBACK create(UnityAudioEffectState* s) {
    if (!s || s->structsize < sizeof(*s) || s->effectdata || s->hostapiversion < minimumHostApi)
        return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    void* memory = HeapAlloc(GetProcessHeap(), 0, sizeof(Data));
    if (!memory) return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    s->effectdata = new(memory) Data;
#ifdef DEVTOOLS_AUDIO_TELEMETRY
    devtools_telemetry::instances.fetch_add(1, std::memory_order_acq_rel);
    if (devtools_telemetry::enabled.load(std::memory_order_acquire))
        devtools_telemetry::dropped.fetch_add(1, std::memory_order_relaxed);
#endif
    return UNITY_AUDIODSP_OK;
}
int UNITY_AUDIODSP_CALLBACK release(UnityAudioEffectState* s) {
    auto* p = data(s);
    if (!p) return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    p->~Data(); HeapFree(GetProcessHeap(), 0, p); s->effectdata = nullptr;
#ifdef DEVTOOLS_AUDIO_TELEMETRY
    devtools_telemetry::instances.fetch_sub(1, std::memory_order_acq_rel);
#endif
    return UNITY_AUDIODSP_OK;
}
int UNITY_AUDIODSP_CALLBACK set(UnityAudioEffectState* s, int index, float value) {
    auto* p = data(s);
    if (!p || index != 0 || !std::isfinite(value) || value < 0.0f || value > 4.0f)
        return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    p->gain.store(value, std::memory_order_relaxed);
    return UNITY_AUDIODSP_OK;
}
int UNITY_AUDIODSP_CALLBACK get(UnityAudioEffectState* s, int index, float* value, char* text) {
    auto* p = data(s);
    if (!p || index != 0 || !value) return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    *value = p->gain.load(std::memory_order_relaxed);
    if (text) text[0] = '\0'; // SDK supplies the value-string storage.
    return UNITY_AUDIODSP_OK;
}
int UNITY_AUDIODSP_CALLBACK reset(UnityAudioEffectState* s) { return set(s, 0, 1.0f); }
int processCore(UnityAudioEffectState* s, float* input, float* output,
                                  unsigned frames, int inChannels, int outChannels) {
    auto* p = data(s);
    if (!p || frames > maxFrames || inChannels < 1 || inChannels > maxChannels || inChannels != outChannels)
        return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    if (frames == 0) return UNITY_AUDIODSP_OK;
    if (!input || !output) return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    const size_t count = size_t(frames) * size_t(inChannels);
    const uintptr_t a = reinterpret_cast<uintptr_t>(input), b = reinterpret_cast<uintptr_t>(output);
    const size_t bytes = count * sizeof(float);
    if (a > UINTPTR_MAX - bytes || b > UINTPTR_MAX - bytes ||
        (a != b && (a < b ? b - a < bytes : a - b < bytes)))
        return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    // Two passes make invalid-input failure atomic; NaN/Inf never reaches output.
    for (size_t i = 0; i < count; ++i) if (!std::isfinite(input[i])) return UNITY_AUDIODSP_ERR_UNSUPPORTED;
    const float gain = p->gain.load(std::memory_order_relaxed);
    // Saturate exceptional magnitude to finite float range, preserving sign.
    for (size_t i = 0; i < count; ++i) {
        const double result = double(input[i]) * gain;
        constexpr double limit = 3.4028234663852886e38;
        output[i] = float(result > limit ? limit : result < -limit ? -limit : result);
    }
    return UNITY_AUDIODSP_OK;
}
int UNITY_AUDIODSP_CALLBACK process(UnityAudioEffectState* s, float* input, float* output,
                                  unsigned frames, int inChannels, int outChannels) {
#ifdef DEVTOOLS_AUDIO_TELEMETRY
    devtools_telemetry::Capture capture(s, frames, inChannels);
    const int result = processCore(s, input, output, frames, inChannels, outChannels);
    capture.finish(result); return result;
#else
    return processCore(s, input, output, frames, inChannels, outChannels);
#endif
}
UnityAudioParameterDefinition parameter = {"Gain", "linear", "Linear gain, 0 to 4", 0, 4, 1, 1, 1};
UnityAudioEffectDefinition definition = {sizeof(UnityAudioEffectDefinition), sizeof(UnityAudioParameterDefinition),
    UNITY_AUDIO_PLUGIN_API_VERSION, 0x010000, 0, 1, 0, "DevTools Gain",
    create, release, reset, process, nullptr, &parameter, set, get, nullptr};
UnityAudioEffectDefinition* definitions[] = {&definition};
}
extern "C" UNITY_AUDIODSP_EXPORT_API int AUDIO_CALLING_CONVENTION
UnityGetAudioEffectDefinitions(UnityAudioEffectDefinition*** destination) {
    if (!destination) return 0;
    *destination = definitions;
    return 1;
}
