#pragma once
#include <array>
#include <cstdint>
namespace dsp_lab { namespace runtime {
// Route IDs are opaque. Caller defines native/FIR mapping and keeps signal state.
template<unsigned Routes, unsigned Channels> class RouteLedger {
    static_assert(Routes>0 && Routes<=32 && Channels>0 && Channels<=32,"bounded masks");
public:
    struct Action { bool valid=false, startFade=false, cancelFade=false; std::uint32_t warm=0, required=0; unsigned current=0, previous=0, pending=0; };
private:
    unsigned current_=0,previous_=0,pending_=0;
    std::uint64_t epoch_=0,frame_=0;
    bool open_=false;
    std::uint32_t required_=0;
    std::array<std::uint32_t,Routes> ready_{};
    static std::uint32_t bit(unsigned r) {return std::uint32_t(1)<<r;}
public:
    bool reset(unsigned route,std::uint64_t epoch) {
        if(route>=Routes)return false;
        current_=previous_=pending_=route;epoch_=epoch;frame_=0;open_=false;required_=0;ready_={};return true;
    }
    Action begin(unsigned request,bool fading,bool unsafe,unsigned safety,std::uint64_t epoch,std::uint64_t frame) {
        Action a;
        if(open_ || request>=Routes || safety>=Routes || epoch!=epoch_)return a;
        pending_=request;
        if(unsafe) {
            const bool live=current_==safety || (fading && previous_==safety);
            a.warm=live?0:bit(safety);
            current_=previous_=pending_=safety;a.cancelFade=true;fading=false;
        } else if(!fading && current_!=pending_) {
            previous_=current_;current_=pending_;a.startFade=true;fading=true;a.warm=bit(current_);
        }
        required_=bit(current_)|(fading?bit(previous_):0);
        frame_=frame;ready_={};open_=true;
        a.valid=true;a.required=required_;a.current=current_;a.previous=previous_;a.pending=pending_;return a;
    }
    bool submit(unsigned route,unsigned channel,std::uint64_t epoch,std::uint64_t frame) {
        if(!open_ || route>=Routes || channel>=Channels || epoch!=epoch_ || frame!=frame_ || !(required_&bit(route)))return false;
        ready_[route]|=std::uint32_t(1)<<channel;return true;
    }
    bool finish() {
        if(!open_)return false;
        constexpr std::uint32_t all=std::uint32_t(~std::uint32_t(0))>>(32-Channels);
        for(unsigned r=0;r<Routes;++r)if((required_&bit(r)) && ready_[r]!=all)return false;
        open_=false;return true;
    }
};
}}
