#pragma once
#include <cstdint>
#include <cstddef>
#include <stdexcept>
namespace dsp_lab::runtime {
struct CausalPrefixMask {
 std::uint64_t unsafe = 0;
 std::size_t count = 0, firstUnsafe = 0;
 // observe(i) advances exactly one chronological observation and returns unsafe.
 // All observations run, including those after the first unsafe sample.
 template<class Observe> static CausalPrefixMask scan(std::size_t n, Observe&& observe) {
  if(n>64) throw std::invalid_argument("prefix mask capacity exceeded");
  CausalPrefixMask out{0,n,n};
  for(std::size_t i=0;i<n;++i) if(observe(i)) {
   out.unsafe |= std::uint64_t{1} << i;
   if(out.firstUnsafe==n) out.firstUnsafe=i;
  }
  return out;
 }
};
}
