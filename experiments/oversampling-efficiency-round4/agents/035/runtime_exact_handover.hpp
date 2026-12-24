// SPDX-License-Identifier: MIT
#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace dsp_lab::runtime {
struct HandoverStamp {
    std::uint64_t epoch=0,frame=0,plan=0,layout=0;
    std::uint32_t sampleRate=0,factor=0,phase=0;
};
inline bool sameHandoverStamp(const HandoverStamp&a,const HandoverStamp&b)noexcept{
    return a.epoch==b.epoch&&a.frame==b.frame&&a.plan==b.plan&&a.layout==b.layout&&
           a.sampleRate==b.sampleRate&&a.factor==b.factor&&a.phase==b.phase;
}
// Exact, one-use evidence gate. This does not prove the caller supplied all state.
class ExactHandoverSentinel {
    HandoverStamp stamp_{}; bool armed_=false;
    static bool sameFinite(const float*a,const float*b,std::size_t n)noexcept{
        if(!a||!b||!n)return false;
        for(std::size_t i=0;i<n;++i)
            if(!std::isfinite(a[i])||!std::isfinite(b[i])||std::memcmp(a+i,b+i,sizeof(float)))return false;
        return true;
    }
public:
    void reset()noexcept{armed_=false;}
    bool observe(const HandoverStamp&a,const HandoverStamp&b,
                 const float*stateA,const float*stateB,std::size_t states,
                 const float*outA,const float*outB,std::size_t outputs,
                 bool completeState)noexcept{
        armed_=false;
        if(!completeState||!a.epoch||!a.plan||!a.layout||!a.sampleRate||!a.factor||
           a.phase>=a.factor||!sameHandoverStamp(a,b))return false;
        if(!sameFinite(stateA,stateB,states)||!sameFinite(outA,outB,outputs))return false;
        stamp_=a;armed_=true;return true;
    }
    // Commit before advancing the frame/phase or changing any relevant state.
    bool consume(const HandoverStamp&current)noexcept{
        const bool result=armed_&&sameHandoverStamp(stamp_,current);armed_=false;return result;
    }
};
}
