#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace dsp_lab { namespace runtime {
// Private proposal. A revision identifies an immutable source snapshot.
template<class T,std::size_t Capacity> class RevisionValueCache {
 static_assert(Capacity>0,"positive capacity");
 struct Entry {std::uint64_t frame=0,revision=0;bool valid=false;T value{};};
 std::array<Entry,Capacity> entries_{};
public:
 void reset() noexcept {for(auto& entry:entries_)entry.valid=false;}
 template<class Compute> T getOrCompute(std::uint64_t frame,std::uint64_t revision,Compute&& compute){
  auto& entry=entries_[frame%Capacity];
  if(!entry.valid||entry.frame!=frame||entry.revision!=revision){
   T value=compute();entry.value=value;entry.frame=frame;entry.revision=revision;entry.valid=true;
  }
  return entry.value;
 }
};
}}
