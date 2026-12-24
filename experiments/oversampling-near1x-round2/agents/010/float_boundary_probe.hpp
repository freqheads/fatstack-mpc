// SPDX-License-Identifier: MIT
#pragma once
#include <cstdint>
#include <cstring>
namespace dsp_lab::validation {
inline std::uint32_t bits(float x){std::uint32_t u;std::memcpy(&u,&x,4);return u;}
inline float value(std::uint32_t u){float x;std::memcpy(&x,&u,4);return x;}
// Search nonnegative finite IEEE754 Float words for a false->true boundary.
// Caller supplies ordered bounds, true upper endpoint, and monotone predicate.
// Finds local adjacent witness; does not establish predicate monotonicity.
template<class Predicate> std::uint32_t firstTrue(std::uint32_t lo,std::uint32_t hi,Predicate p){while(lo<hi){auto m=lo+(hi-lo)/2;if(p(value(m)))hi=m;else lo=m+1;}return lo;}
}
