// Experimental Fatstack-specific routing around shared DSP Lab FIR kernels.
#pragma once
#if FATSTACK_FIR_BACKEND == 2
#include <dsp_lab/runtime_cmsis_fir.hpp>
#else
#include <dsp_lab/runtime_fir.hpp>
#endif
#include <array>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>

class FatstackLimiterIsland {
#if FATSTACK_FIR_BACKEND == 2
    using Kernel=dsp_lab::runtime::CmsisFirF64;
#else
    using Kernel=dsp_lab::runtime::FirF64;
#endif
    struct Frame {
        double input[2]{};
        float legacy[2]{};
        float knee=.9f;
        double gain=1;
        bool active=false,post=false;
    };
    struct Path {
        int factor=2;
        std::array<dsp_lab::runtime::PolyphaseFirF64<Kernel>,2> up;
        std::array<Kernel,2> down;
        std::array<std::array<double,64>,2> output{};
        void configure(int f) {
            factor=f;std::vector<double> taps(std::size_t(32*f+1));double total=0;
            constexpr double pi=3.14159265358979323846;
            for(std::size_t k=0;k<taps.size();++k){const double t=double(k)-double(taps.size()-1)/2;
                const double cutoff=.46/f;
                taps[k]=(t==0?2*cutoff:std::sin(2*pi*cutoff*t)/(pi*t))
                    *(.42-.5*std::cos(2*pi*k/(taps.size()-1))+.08*std::cos(4*pi*k/(taps.size()-1)));total+=taps[k];}
            for(auto& t:taps)t/=total;auto interpolation=taps;for(auto& t:interpolation)t*=f;
            for(int c=0;c<2;++c){up[c].configure(interpolation,unsigned(f),64);down[c].configure(taps,std::size_t(64*f),unsigned(f));}
        }
        void reset(){for(int c=0;c<2;++c){up[c].reset();down[c].reset();}}
        void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {
            for(int c=0;c<2;++c){
                std::array<double,64> in{};std::array<double,512> hi{};
                for(int n=0;n<count;++n)in[n]=history[(start+n)&127].input[c];
                up[c].process(in.data(),hi.data(),std::size_t(count));
                for(int n=0;n<count;++n){const auto t=start+std::uint64_t(n);
                    // Audio interpolation has16 base frames of group delay.
                    const auto& a=history[(t-16)&127];const auto& b=history[(t-15)&127];
                    for(int phase=0;phase<factor;++phase){
                        const float knee=float(double(a.knee)+(double(b.knee)-a.knee)*double(phase)/factor);
                        const float x=float(hi[n*factor+phase]);
                        // Interpolation can ring before the base-rate activity gate wakes.
                        // The memoryless clip must therefore always bound its own input.
                        hi[n*factor+phase]=fatstackDynamics::softClip(x,knee);
                    }
                }
                down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));
            }
        }
    };
    std::array<Frame,128> history{};
    std::array<Path,3> paths;
    std::array<std::vector<float>,2> output;
    std::uint64_t cursor=0,epochStart=0;
    int mode=0,previous=0,requested=0,remaining=0,writeOffset=0;
    static constexpr int fadeFrames=512;
    float value(int selected,int channel,int n,std::uint64_t start)const {
        const auto& delayed=history[(start+std::uint64_t(n)-32)&127];
        if(selected==0)return delayed.legacy[channel];
        const float x=float(paths[std::size_t(selected-1)].output[channel][n]);
        const double y=delayed.post?fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f)):x;
        return float(y*delayed.gain);
    }
    void change() {
        if(remaining||mode==requested)return;
        previous=mode;mode=requested;remaining=fadeFrames;
#ifndef FATSTACK_ISLAND_SHADOW
        if(mode){auto& path=paths[std::size_t(mode-1)];path.reset();
            const auto first=std::max(epochStart,cursor>64?cursor-64:std::uint64_t(0));
            if(cursor>first)path.render(history,first,int(cursor-first));
        }
#endif
    }
public:
    void reserve(int capacity){for(auto& v:output)v.resize(std::size_t(capacity));}
    void prepare(int capacity){for(int i=0;i<3;++i)paths[std::size_t(i)].configure(2<<i);reserve(capacity);reset(0);}
    void reset(int initial){history={};cursor=epochStart=0;mode=previous=requested=initial;remaining=writeOffset=0;for(auto& p:paths)p.reset();}
    void rateChanged(){for(auto& p:paths)p.reset();epochStart=cursor;remaining=0;previous=mode;}
    void begin(int selected){requested=std::clamp(selected,0,3);writeOffset=0;}
    void copy(float*const* destination,int count)const {for(int c=0;c<2;++c)std::copy(output[c].data(),output[c].data()+count,destination[c]);}
    static void observe(void* state,const double* left,const double* right,const float* knees,
                        const float* legacyL,const float* legacyR,const double* gains,bool active,bool post,int count){
        static_cast<FatstackLimiterIsland*>(state)->capture(left,right,knees,legacyL,legacyR,gains,active,post,count);
    }
    void capture(const double* left,const double* right,const float* knees,
                 const float* legacyL,const float* legacyR,const double* gains,bool active,bool post,int count){
        // Warm before current writes: all previous80 input/control frames must remain available.
        change();
        for(int n=0;n<count;++n){auto& f=history[(cursor+std::uint64_t(n))&127];f.input[0]=left[n];f.input[1]=right[n];f.legacy[0]=legacyL[n];f.legacy[1]=legacyR[n];f.knee=knees[n];f.gain=gains[n];f.active=active;f.post=post;}
#ifdef FATSTACK_ISLAND_SHADOW
        for(auto& path:paths)path.render(history,cursor,count);
#else
        if(mode)paths[std::size_t(mode-1)].render(history,cursor,count);
        if(remaining&&previous&&previous!=mode)paths[std::size_t(previous-1)].render(history,cursor,count);
#endif
        for(int n=0;n<count;++n){const double fade=remaining?1-double(remaining)/fadeFrames:1;
            for(int c=0;c<2;++c){const float y=value(mode,c,n,cursor);
                output[c][std::size_t(writeOffset+n)]=remaining?float(value(previous,c,n,cursor)*(1-fade)+y*fade):y;}
            if(remaining)--remaining;
        }
        cursor+=std::uint64_t(count);writeOffset+=count;
    }
};
