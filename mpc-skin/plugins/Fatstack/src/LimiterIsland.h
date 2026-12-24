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
        double interpolationL1=1;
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
            interpolationL1=1;
            for(int phase=0;phase<f;++phase){double sum=0;for(std::size_t k=std::size_t(phase);k<interpolation.size();k+=std::size_t(f))sum+=std::abs(interpolation[k]);interpolationL1=std::max(interpolationL1,sum);}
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
    double sampleRate=48000,interpolationBound=1;
    std::uint64_t safeFrames=0,replayFrames=0,switches=0,safetyUpshifts=0;
    std::array<std::uint64_t,4> selectedFrames{};
    void warm(int target) {
#ifndef FATSTACK_ISLAND_SHADOW
        if(target){auto& path=paths[std::size_t(target-1)];path.reset();
            const auto first=std::max(epochStart,cursor>64?cursor-64:std::uint64_t(0));
            if(cursor>first){path.render(history,first,int(cursor-first));replayFrames+=cursor-first;}
        }
#else
        (void)target;
#endif
    }
#ifdef FATSTACK_ISLAND_AUTO
    void automatic(const double* left,const double* right,const float* knees,int count) {
        if(requested==0){safeFrames=0;return;}
        double peak=0;float knee=1;
        // Bound every interpolation phase over current and recent limiter inputs.
        //64 input frames cover the combined FIR support;80 also cover knee delay.
        for(std::uint64_t back=1;back<=std::min<std::uint64_t>(80,cursor);++back){const auto& f=history[(cursor-back)&127];peak=std::max(peak,std::max(std::abs(f.input[0]),std::abs(f.input[1])));knee=std::min(knee,f.knee);}
        for(int n=0;n<count;++n){peak=std::max(peak,std::max(std::abs(left[n]),std::abs(right[n])));knee=std::min(knee,knees[n]);}
        const bool linear=peak*interpolationBound<double(knee)*.98;
        safeFrames=linear?safeFrames+std::uint64_t(count):0;
        requested=linear&&safeFrames>=std::uint64_t(sampleRate*.25)?1:3;
        if(!linear&&(mode==1||mode==2)){
            // The old path was permitted only while provably linear. Resume8x
            // before processing this whole input chunk, rather than fading its
            // nonlinear onset through a lower factor for512 frames.
            const bool highPathIsLive=remaining&&previous==3;
            if(!highPathIsLive)warm(3);
            mode=previous=3;remaining=0;++switches;++safetyUpshifts;
        }
    }
#endif
    float value(int selected,int channel,int n,std::uint64_t start)const {
        const auto& delayed=history[(start+std::uint64_t(n)-32)&127];
        if(selected==0)return delayed.legacy[channel];
        const float x=float(paths[std::size_t(selected-1)].output[channel][n]);
        const double y=delayed.post?fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f)):x;
        return float(y*delayed.gain);
    }
    void change() {
        if(remaining||mode==requested)return;
        previous=mode;mode=requested;remaining=fadeFrames;++switches;
        warm(mode);
    }
public:
    void reserve(int capacity){for(auto& v:output)v.resize(std::size_t(capacity));}
    void prepare(int capacity,double rate){sampleRate=rate;interpolationBound=1;for(int i=0;i<3;++i){paths[std::size_t(i)].configure(2<<i);interpolationBound=std::max(interpolationBound,paths[std::size_t(i)].interpolationL1);}reserve(capacity);reset(0);}
    void reset(int initial){history={};cursor=epochStart=0;mode=previous=requested=initial;
#ifdef FATSTACK_ISLAND_AUTO
        if(initial)mode=previous=3;
#endif
        remaining=writeOffset=0;safeFrames=replayFrames=switches=safetyUpshifts=0;selectedFrames={};for(auto& p:paths)p.reset();}
    void rateChanged(double rate){sampleRate=rate;safeFrames=0;}
    void counters(std::uint64_t* values)const{for(int i=0;i<4;++i)values[i]=selectedFrames[std::size_t(i)];values[4]=switches;values[5]=replayFrames;values[6]=safetyUpshifts;}
    std::size_t storageBytes()const{std::size_t bytes=sizeof(*this);for(const auto& v:output)bytes+=v.capacity()*sizeof(float);for(const auto& p:paths)for(int c=0;c<2;++c)bytes+=p.up[c].storageBytes()+p.down[c].storageBytes();return bytes;}
    void begin(int selected){requested=std::clamp(selected,0,3);writeOffset=0;}
    void copy(float*const* destination,int count)const {for(int c=0;c<2;++c)std::copy(output[c].data(),output[c].data()+count,destination[c]);}
    static void observe(void* state,const double* left,const double* right,const float* knees,
                        const float* legacyL,const float* legacyR,const double* gains,bool active,bool post,int count){
        static_cast<FatstackLimiterIsland*>(state)->capture(left,right,knees,legacyL,legacyR,gains,active,post,count);
    }
    void capture(const double* left,const double* right,const float* knees,
                 const float* legacyL,const float* legacyR,const double* gains,bool active,bool post,int count){
        // Warm before current writes: all previous80 input/control frames must remain available.
#ifdef FATSTACK_ISLAND_AUTO
        automatic(left,right,knees,count);
#endif
        change();
        selectedFrames[std::size_t(mode)]+=std::uint64_t(count);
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
