#pragma once
#include <cstdint>
#include <dsp_lab/runtime_smoothing.hpp>
namespace fatstackControls {
// A sleeping control advances once with the elapsed-time Float decay.
// Repeated per-frame smoothing has different rounding and is not equivalent.
inline float elapsedDecay(float decay,uint64_t frames) {
    return dsp_lab::runtime::elapsedDecay(decay,frames);
}
}
