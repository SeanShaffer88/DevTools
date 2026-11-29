// Original MIT independent consumer of the ACTUAL packed DLL and SDK ABI.
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <cfloat>
#include <climits>
#include <limits>
#include <initializer_list>
#include "AudioPluginInterface.h"

static int assertions = 0, failures = 0;
#define CHECK(x) do { ++assertions; if (!(x)) { ++failures; std::printf("FAIL line=%d: %s\n", __LINE__, #x); } } while (0)
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    // Explicit absolute DLL path; search dependencies only beside it and System32.
    HMODULE module = LoadLibraryExA(argv[1], nullptr, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    CHECK(module != nullptr);
    if (!module) { std::printf("Load error=%lu\n", GetLastError()); return 1; }
    using Entry = int (AUDIO_CALLING_CONVENTION*)(UnityAudioEffectDefinition***);
    auto entry = reinterpret_cast<Entry>(GetProcAddress(module, "UnityGetAudioEffectDefinitions"));
    CHECK(entry != nullptr);
    if (!entry) { FreeLibrary(module); return 1; }
    CHECK(entry(nullptr) == 0);
    UnityAudioEffectDefinition** defs = nullptr;
    CHECK(entry(&defs) == 1);
    CHECK(defs && defs[0]);
    if (!defs || !defs[0]) { FreeLibrary(module); return 1; }
    auto& d = *defs[0];
    CHECK(sizeof(UnityAudioEffectState) == 80);
    CHECK(d.structsize == sizeof(UnityAudioEffectDefinition));
    CHECK(d.paramstructsize == sizeof(UnityAudioParameterDefinition));
    CHECK(d.apiversion == UNITY_AUDIO_PLUGIN_API_VERSION);
    CHECK(d.pluginversion == 0x010000);
    CHECK(d.channels == 0 && d.numparameters == 1 && d.flags == 0);
    CHECK(std::strcmp(d.name, "DevTools Gain") == 0);
    CHECK(d.create && d.release && d.reset && d.process && d.setfloatparameter && d.getfloatparameter);
    CHECK(d.paramdefs && d.paramdefs[0].min == 0 && d.paramdefs[0].max == 4 && d.paramdefs[0].defaultval == 1);
    CHECK(d.create(nullptr) != 0);
    UnityAudioEffectState shortState{}; shortState.structsize = 8;
    CHECK(d.create(&shortState) != 0);
    UnityAudioEffectState oldState{}; oldState.structsize = sizeof(oldState);
    oldState.hostapiversion = 0x010401;
    CHECK(d.create(&oldState) != 0);
    UnityAudioEffectState supportedState{}; supportedState.structsize=sizeof(supportedState);supportedState.hostapiversion=0x010402;supportedState.samplerate=48000;
    CHECK(d.create(&supportedState)==0);
    CHECK(d.setfloatparameter(&supportedState,0,2.f)==0);
    float compatibilityInput[2]={.25f,-.125f},compatibilityOutput[2]{};
    CHECK(d.process(&supportedState,compatibilityInput,compatibilityOutput,1,2,2)==0);
    CHECK(compatibilityOutput[0]==.5f && compatibilityOutput[1]==-.25f);
    CHECK(d.release(&supportedState)==0 && supportedState.effectdata==nullptr);
    UnityAudioEffectState state{}; state.structsize = sizeof(state); state.samplerate = 48000;
    state.hostapiversion = UNITY_AUDIO_PLUGIN_API_VERSION;
    CHECK(d.process(&state, nullptr, nullptr, 0, 1, 1) != 0);
    CHECK(d.create(&state) == 0);
    CHECK(d.create(&state) != 0);
    float value = -1; char text[16]; std::memset(text, 'x', sizeof(text));
    CHECK(d.getfloatparameter(&state, 0, &value, text) == 0 && value == 1 && text[0] == 0 && text[1] == 'x');
    CHECK(d.getfloatparameter(&state, 1, &value, nullptr) != 0);
    CHECK(d.getfloatparameter(&state, 0, nullptr, nullptr) != 0);
    CHECK(d.setfloatparameter(&state, -1, 1) != 0);
    for (float bad : {-1.f, 4.01f, std::numeric_limits<float>::infinity(), std::numeric_limits<float>::quiet_NaN()})
        CHECK(d.setfloatparameter(&state, 0, bad) != 0);
    CHECK(d.getfloatparameter(&state, 0, &value, nullptr) == 0 && value == 1);
    CHECK(d.process(&state, nullptr, nullptr, 0, 1, 1) == 0);
    float input[10] = {9876, -1, -.5f, 0, .25f, .5f, 1, -.25f, .75f, 9876};
    float output[10];
    auto guarded = [&] { for (float &f : output) f = 9876; };
    for (int channels : {1, 2, 4, 8}) {
        guarded();
        CHECK(d.process(&state, input + 1, output + 1, 8 / channels, channels, channels) == 0);
        CHECK(output[0] == 9876 && output[9] == 9876);
        for (int i = 1; i <= 8; ++i) CHECK(output[i] == input[i]);
    }
    CHECK(d.setfloatparameter(&state, 0, 2) == 0);
    guarded();
    CHECK(d.process(&state, input + 1, output + 1, 4, 2, 2) == 0);
    for (int i = 1; i <= 8; ++i) CHECK(output[i] == 2 * input[i]);
    CHECK(output[0] == 9876 && output[9] == 9876);
    CHECK(d.process(&state, input + 1, input + 1, 8, 1, 1) == 0);
    CHECK(input[0] == 9876 && input[9] == 9876 && input[1] == -2 && input[8] == 1.5f);
    CHECK(d.reset(&state) == 0);
    CHECK(d.getfloatparameter(&state, 0, &value, nullptr) == 0 && value == 1);
    guarded();
    CHECK(d.process(&state, nullptr, output + 1, 1, 1, 1) != 0);
    CHECK(d.process(&state, input + 1, nullptr, 1, 1, 1) != 0);
    CHECK(d.process(nullptr, input + 1, output + 1, 1, 1, 1) != 0);
    CHECK(d.process(&state, input + 1, output + 1, UINT_MAX, INT_MAX, INT_MAX) != 0);
    CHECK(d.process(&state, input + 1, output + 1, 65537, 1, 1) != 0);
    for (int channels : {0, -1, 33, INT_MAX}) CHECK(d.process(&state, input + 1, output + 1, 1, channels, channels) != 0);
    CHECK(d.process(&state, input + 1, output + 1, 1, 1, 2) != 0);
    CHECK(d.process(&state, input + 1, input + 2, 4, 1, 1) != 0);
    for (float f : output) CHECK(f == 9876);
    for (float bad : {std::numeric_limits<float>::infinity(), -std::numeric_limits<float>::infinity(), std::numeric_limits<float>::quiet_NaN()}) {
        input[4] = bad; guarded();
        CHECK(d.process(&state, input + 1, output + 1, 8, 1, 1) != 0);
        for (float f : output) CHECK(f == 9876);
    }
    float extremes[] = {FLT_MAX, -FLT_MAX}; float saturated[2]{};
    CHECK(d.setfloatparameter(&state, 0, 4) == 0);
    CHECK(d.process(&state, extremes, saturated, 1, 2, 2) == 0);
    CHECK(saturated[0] == FLT_MAX && saturated[1] == -FLT_MAX);
    CHECK(d.release(&state) == 0 && state.effectdata == nullptr);
    CHECK(d.release(&state) != 0);
    CHECK(d.setfloatparameter(&state, 0, 1) != 0);
    for (int i = 0; i < 100; ++i) {
        CHECK(d.create(&state) == 0);
        CHECK(d.getfloatparameter(&state, 0, &value, nullptr) == 0 && value == 1);
        CHECK(d.release(&state) == 0 && state.effectdata == nullptr);
    }
    CHECK(FreeLibrary(module) != 0);
    std::printf("DCC_NATIVE_RESULT assertions=%d failures=%d\n", assertions, failures);
    return failures ? 1 : 0;
}
