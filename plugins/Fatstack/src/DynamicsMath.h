// Independent public fastapprox + elementary compressor/soft-clip equations.
#pragma once
#include "FastApproxMath.h"
#include <dsp_lab/runtime_dynamics.hpp>
#include <algorithm>
#include <cmath>
#include <limits>
namespace fatstackDynamics {
// Keep ordinary Float results unchanged. A finite input can overflow a gain
// multiplication; contain that overflow before it reaches the detector state.
inline float finiteSample(float input) {
    return dsp_lab::runtime::finiteSaturate(input);
}
inline float multiply(float input,float gain) {
    return finiteSample(input*gain);
}
inline float threshold(float fatness) {
    volatile float attenuation=34.f*fatness;
    volatile float decibels=-1.f-attenuation;
    return fatstackMath::pow(10.f,decibels/20.f);
}
inline double decay(bool rising) {
    const float seconds=rising?.00269f:.0329f;
    return static_cast<float>(std::exp(-1.0/double(44100.f*seconds)));
}
inline double envelope(double previous,float input) {
    if(!std::isfinite(previous))previous=0.;
    const double level=finiteSample(input);
    return std::fma(previous-level,decay(level>previous),level);
}
inline float reduction(float level,float threshold) {
    // Keep the measured fastapprox functions and 10:1 gain curve.
    return dsp_lab::runtime::compressorReduction(level,threshold,.1f,
        [](float x){return fatstackMath::log2(x);},[](float x){return fatstackMath::exp2(x);});
}
inline float softClip(float input,float knee) {
    return dsp_lab::runtime::softClip(input,knee);
}
}
