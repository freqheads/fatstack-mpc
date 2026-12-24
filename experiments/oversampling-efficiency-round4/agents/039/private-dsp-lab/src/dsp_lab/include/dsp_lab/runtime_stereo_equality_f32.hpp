#pragma once
#include <cstddef>
#include <cstring>
namespace dsp_lab { namespace runtime {
// Caller owns paired identical processing/state and must observe every FIR input.
class StereoEqualitySinceResetF32 {
    bool equal_=true;
public:
    void resetAfterPairedStateReset() noexcept { equal_=true; }
    void invalidate() noexcept { equal_=false; }
    bool valid() const noexcept { return equal_; }
    bool observe(float left,float right) noexcept {
        if(equal_ && std::memcmp(&left,&right,sizeof(float))!=0)equal_=false;
        return equal_;
    }
};
}}
