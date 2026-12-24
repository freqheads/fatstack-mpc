#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace dsp_lab { namespace runtime {
// Exact frame-addressed metadata; never an audio-output cache or FIR permit.
template<class Values,std::size_t Capacity> class FrameActivityCache {
 static_assert(Capacity>0,"nonempty cache");
 struct Slot { std::uint64_t frame=0,epoch=0; Values values{};bool valid=false; };
 std::array<Slot,Capacity> slots_{};
 public:
 void reset() noexcept {for(auto& s:slots_)s.valid=false;}
 void publish(std::uint64_t epoch,std::uint64_t first,const Values* values,std::size_t count) noexcept {
  // Caller publishes only completed frames; a pending suffix is not visible.
  for(std::size_t i=0;i<count;++i){auto& s=slots_[(first+i)%Capacity];s.valid=false;s.frame=first+i;s.epoch=epoch;s.values=values[i];s.valid=true;}
 }
 const Values* find(std::uint64_t epoch,std::uint64_t frame) const noexcept {
  const auto& s=slots_[frame%Capacity];return s.valid&&s.frame==frame&&s.epoch==epoch?&s.values:nullptr;
 }
};
// Real FIR output ALWAYS takes fixed post multiplication, irrespective of flags.
// Gain is the delayed gain associated with that output frame by the caller.
template<class Multiply> inline float firFramePost(float sample,float fixedPost,double gain,Multiply multiply) noexcept {
 const double post=multiply(sample,fixedPost);return float(post*gain);
}
}}
