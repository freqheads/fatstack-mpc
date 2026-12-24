#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <type_traits>
namespace dsp_lab { namespace runtime {
// Private proposal: generation protects memoized values, never audio history.
template<class T, std::size_t Capacity, class Generation=std::uint64_t>
class ResetGenerationValueCache {
 static_assert(Capacity>0,"positive capacity required");
 static_assert(std::is_unsigned<Generation>::value && !std::is_same<Generation,bool>::value,"unsigned non-bool generation required");
 struct Entry {std::uint64_t frame=0;Generation generation=0;T value{};};
 std::array<Entry,Capacity> entries_{};
 Generation generation_=1;
 std::uint64_t sourceEpoch_=0;
 bool sourceKnown_=false;
 void invalidate() noexcept {
  if(generation_==std::numeric_limits<Generation>::max()) {
   for(auto& entry:entries_)entry.generation=0;
   generation_=1;
  } else ++generation_;
 }
public:
 void reset() noexcept {invalidate();sourceKnown_=false;}
 template<class Compute> T getOrCompute(std::uint64_t frame,std::uint64_t sourceEpoch,Compute&& compute) {
  if(!sourceKnown_){sourceEpoch_=sourceEpoch;sourceKnown_=true;}
  else if(sourceEpoch_!=sourceEpoch){invalidate();sourceEpoch_=sourceEpoch;}
  auto& entry=entries_[frame%Capacity];
  if(entry.generation!=generation_ || entry.frame!=frame){
   T next=compute();entry.value=next;entry.frame=frame;entry.generation=generation_;
  }
  return entry.value;
 }
};
}}
