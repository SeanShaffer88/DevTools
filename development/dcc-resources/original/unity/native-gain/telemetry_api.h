// Original MIT. Optional diagnostic ABI; no initialization or side effects.
#pragma once
#include <cstdint>
namespace devtools_telemetry {
struct Row {
    int64_t begin, end;
    uint32_t frames, channels, rate, result, threadId, reserved;
};
struct Summary {
    uint32_t size, rowSize, count, dropped;
    int64_t frequency;
    uint32_t instances, enabled, writers, reserved;
};
static_assert(sizeof(Row) == 40 && sizeof(Summary) == 40, "Telemetry ABI");
}
