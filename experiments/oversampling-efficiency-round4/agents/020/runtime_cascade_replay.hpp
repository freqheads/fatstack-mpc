#pragma once
#include <cstddef>
#include <limits>
#include <stdexcept>
namespace dsp_lab { namespace runtime {
// Phase-aligned up-FIR -> memoryless map -> down-FIR, zero state.
// Indices are last possibly nonzero coefficient indices at high rate.
inline std::size_t cascadeReplayFrames(std::size_t upLast,std::size_t downLast,unsigned factor) {
 if(!factor || upLast>std::numeric_limits<std::size_t>::max()-downLast)throw std::invalid_argument("invalid FIR support");
 const auto sum=upLast+downLast;
 return sum/factor+std::size_t(sum%factor!=0);
}
}}
