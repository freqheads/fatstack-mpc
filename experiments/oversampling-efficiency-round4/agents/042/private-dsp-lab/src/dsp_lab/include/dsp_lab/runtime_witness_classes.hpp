#pragma once
#include <cstdint>
#include <cstring>
#include <limits>
#if defined(__SSE__)
#include <xmmintrin.h>
#endif
namespace dsp_lab { namespace runtime {
// Private proposal. A classification observation, never an audio transform.
static_assert(sizeof(float)==4 && std::numeric_limits<float>::is_iec559, "IEEE binary32 required");
inline std::uint32_t witnessBits(const float& x) noexcept { std::uint32_t u; std::memcpy(&u,&x,4); return u; }
enum class WitnessClass { positiveZero, negativeZero, subnormal, normal, infinity, nan };
inline WitnessClass witnessClass(const float& x) noexcept {
 auto u=witnessBits(x); auto a=u & 0x7fffffffU; auto e=a & 0x7f800000U;
 if (!a) return u ? WitnessClass::negativeZero : WitnessClass::positiveZero;
 if (!e) return WitnessClass::subnormal;
 if (e!=0x7f800000U) return WitnessClass::normal;
 return (a & 0x007fffffU) ? WitnessClass::nan : WitnessClass::infinity;
}
struct WitnessEnvironment { unsigned arch; std::uint64_t controls; bool known; };
inline WitnessEnvironment witnessEnvironment() noexcept {
#if defined(__aarch64__)
 std::uint64_t fpcr; __asm__ volatile("mrs %0, fpcr" : "=r"(fpcr)); return {2,fpcr,true};
#elif defined(__SSE__)
 return {1,static_cast<std::uint64_t>(_mm_getcsr() & 0xffc0U),true}; // omit sticky status
#else
 return {0,0,false};
#endif
}
inline bool sameWitnessEnvironment(WitnessEnvironment a,WitnessEnvironment b) noexcept {
 return a.known && b.known && a.arch==b.arch && a.controls==b.controls;
}
enum class WitnessArithmetic { explicitSeparate, sdkDefault };
struct WitnessPolicy { WitnessEnvironment environment; WitnessArithmetic arithmetic; };
// Cheap necessary condition only. False => original path; true is NOT a permit
// to bypass state, filters, latency, tail or output arithmetic.
inline bool witnessInputCandidate(const float& x,const float& positiveNormalBound,
                                  WitnessPolicy captured,WitnessPolicy current) noexcept {
 if (!sameWitnessEnvironment(captured.environment,current.environment) || captured.arithmetic!=current.arithmetic) return false;
 if (witnessClass(positiveNormalBound)!=WitnessClass::normal || (witnessBits(positiveNormalBound)>>31)) return false;
 auto c=witnessClass(x);
 if (c!=WitnessClass::normal && c!=WitnessClass::positiveZero) return false;
 return (witnessBits(x)&0x7fffffffU)<=witnessBits(positiveNormalBound);
}
}}
