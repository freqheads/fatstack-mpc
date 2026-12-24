#pragma once
#include "runtime_cmsis_fir_f32.hpp"
namespace dsp_lab { namespace runtime {
// Independent state: CMSIS cannot accept two pState pointers in a call.
class CmsisStereoBlocksF32 {
    CmsisFirF32 lanes_[2];
public:
    void configure(const std::vector<float>& c,std::size_t maximum,unsigned stride=1) {
        for(auto& lane:lanes_)lane.configure(c,maximum,stride);
    }
    void reset() noexcept { for(auto& lane:lanes_)lane.reset(); }
    bool process(const float* const* left,const float* const* right,
                 float* const* outLeft,float* const* outRight,
                 const std::size_t* counts,std::size_t blocks) noexcept {
        // Block-major/channel-minor, versus baseline channel-major/block-minor.
        for(std::size_t b=0;b<blocks;++b)
            if(!lanes_[0].process(left[b],outLeft[b],counts[b]) ||
               !lanes_[1].process(right[b],outRight[b],counts[b]))return false;
        return true;
    }
};
}}
