// Experimental Fatstack-specific routing around shared DSP Lab FIR kernels.
#pragma once
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_tanh_lut.hpp>
inline const dsp_lab::runtime::CubicTanhLut<512,true> fatstackIslandTanhTable;
#include <dsp_lab/runtime_softclip_block.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
inline const dsp_lab::runtime::HermiteTanhBlock<512> fatstackHermiteBlock;
#include "GuardbandCoefficients.h"
#include <dsp_lab/runtime_monotonic_window.hpp>
#include <cstring>
#include <dsp_lab/runtime_lti_variation_guard.hpp>
#include <dsp_lab/runtime_planar_output_view.hpp>
#include <dsp_lab/runtime_lived_unsafe_extrema.hpp>
#include <array>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>

class FatstackLimiterIsland {
    using Kernel=dsp_lab::runtime::CmsisFirF32;
    struct Frame {
        double input[2]{};
        float legacy[2]{};
        float knee=.9f;
        double gain=1;
        bool active=false,post=false;
    };
    struct Path {
        int factor=2;bool equalSinceReset=true;std::uint64_t sharedFrames=0;
        double interpolationL1=1;
        dsp_lab::runtime::LtiSecondDifferenceModel linearResponse;
        std::array<dsp_lab::runtime::PolyphaseFirF32<Kernel>,2> up;
        std::array<Kernel,2> down;
        std::array<std::array<float,64>,2> output{};
        void configure(int f) {
            factor=f;auto taps=fatstackGuardband::taps(f);auto interpolation=taps;for(auto& t:interpolation)t*=f;
            for(auto& tap:interpolation)tap=double(float(tap));
            interpolationL1=1;
            for(int phase=0;phase<f;++phase){double sum=0;for(std::size_t k=std::size_t(phase);k<interpolation.size();k+=std::size_t(f))sum+=std::abs(interpolation[k]);interpolationL1=std::max(interpolationL1,sum);}
            std::vector<float> up32(interpolation.begin(),interpolation.end()),down32(taps.begin(),taps.end());
            linearResponse=dsp_lab::runtime::makeLtiSecondDifferenceModel(up32,down32,unsigned(f),32);
            for(int c=0;c<2;++c){up[c].configure(up32,unsigned(f),64);down[c].configure(down32,std::size_t(64*f),unsigned(f));}
        }
        void reset(){equalSinceReset=true;sharedFrames=0;for(int c=0;c<2;++c){up[c].reset();down[c].reset();}}
        void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {
            // Both channels use the same knee timeline. Keep the original
            // double expression for ramps; finite positive constants cast exactly.
            const float firstKnee=history[(start-16)&127].knee;
            bool constantKnee=firstKnee>0.f&&std::isfinite(firstKnee);
            if(constantKnee)for(int n=1;n<=count;++n)
                if(history[(start+std::uint64_t(n)-16)&127].knee!=firstKnee){constantKnee=false;break;}
            std::array<float,512> phaseKnees;
            if(!constantKnee)for(int n=0;n<count;++n){
                const auto t=start+std::uint64_t(n);
                const auto& a=history[(t-16)&127];const auto& b=history[(t-15)&127];
                for(int phase=0;phase<factor;++phase)
                    phaseKnees[n*factor+phase]=float(double(a.knee)+(double(b.knee)-a.knee)*double(phase)/factor);
            }
            // Equality is tracked from reset across EVERY render, including warm/replay.
            // Float conversion is precisely the FIR input contract; signed zeros differ.
            if(equalSinceReset)for(int n=0;n<count;++n){float l=float(history[(start+n)&127].input[0]),r=float(history[(start+n)&127].input[1]);
                if(std::memcmp(&l,&r,sizeof(float))!=0){equalSinceReset=false;break;}}
            for(int c=0;c<2;++c){
                if(c==1 && equalSinceReset){
                    bool copied=up[1].signalPlanCompatibleWith(up[0])&&down[1].signalPlanCompatibleWith(down[0])&&up[1].copySignalHistoryFrom(up[0])&&down[1].copySignalHistoryFrom(down[0]);
                    if(copied){sharedFrames+=count;std::copy(output[0].begin(),output[0].begin()+count,output[1].begin());continue;}
                    equalSinceReset=false;
                }
                std::array<float,64> in{};std::array<float,512> hi{};
                for(int n=0;n<count;++n)in[n]=history[(start+n)&127].input[c];
                up[c].process(in.data(),hi.data(),std::size_t(count));
                if(constantKnee){
                    fatstackHermiteBlock.softClip(hi.data(),std::size_t(count*factor),firstKnee);
                }else{
                    for(int p=0;p<count*factor;++p)
                        hi[p]=dsp_lab::runtime::softClipWithTanh(hi[p],phaseKnees[p],fatstackIslandTanhTable);
                }
                down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));
            }
        }
    };
    std::array<Frame,128> history{};
    std::array<Path,3> paths;
    std::array<std::vector<float>,2> output;
    dsp_lab::runtime::PlanarOutputView<float,2> offOutput;
    std::uint64_t cursor=0,epochStart=0;
    int mode=0,previous=0,requested=0,remaining=0,writeOffset=0,ceiling=0;
    static constexpr int fadeFrames=512;
    bool initialLinearPermit=true;
    double sampleRate=48000,interpolationBound=1;
    std::uint64_t safeFrames=0,replayFrames=0,switches=0,safetyUpshifts=0;
    std::array<std::uint64_t,4> selectedFrames{};
    void warm(int target) {
#ifndef FATSTACK_ISLAND_SHADOW
        if(target && target<4){auto& path=paths[std::size_t(target-1)];path.reset();
            const auto first=std::max(epochStart,cursor>64?cursor-64:std::uint64_t(0));
            if(cursor>first){path.render(history,first,int(cursor-first));replayFrames+=cursor-first;}
        }
#else
        (void)target;
#endif
    }
#ifdef FATSTACK_ISLAND_AUTO
    dsp_lab::runtime::LivedUnsafeExtrema<double,float,81> livedExtrema;
    dsp_lab::runtime::VariationWindow<2,81> variationWindow;
    static constexpr double relativeTransparencyBudget=2.5e-4,absoluteTransparencyBudget=2e-5,numericalReferenceFloor=1e-6;
    std::uint64_t certifiedFrames=0;
    // Private plugin policy: a permit only; a failed bound never changes routes.
    void rebuildQueues(){} // Independent observation ring rebuilds only at expiration.
    bool permitsLinear(const double*,const double*,const float*,int){return false;} // Causal per-frame guard only.
    struct Observation {bool linear; int request;};
    Observation observeFrame(double left,double right,float kneeValue){
        const double samplePeak=std::max(std::abs(left),std::abs(right));
        const bool finite=std::isfinite(left)&&std::isfinite(right)&&std::isfinite(kneeValue);
        const bool witness=finite&&samplePeak*interpolationBound>=double(std::min(1.f,kneeValue))*.98;
        const auto extrema=livedExtrema.push(samplePeak,kneeValue,witness,finite);
        const auto variation=variationWindow.push({double(float(left)),double(float(right))});
        const bool eligible=finite&&!extrema.forcedNegative&&extrema.high*interpolationBound<double(std::min(1.f,extrema.low))*.98;
        const bool linear=eligible&&paths[std::size_t(ceiling-1)].linearResponse.allows(variation,relativeTransparencyBudget,absoluteTransparencyBudget,numericalReferenceFloor);
        if(!linear)initialLinearPermit=false;
        safeFrames=linear?safeFrames+1:0;
        return {linear,linear&&(initialLinearPermit||safeFrames>=std::uint64_t(81))?ceiling+3:ceiling};
    }
    void applyObservation(Observation o){
        requested=o.request;
        if(!o.linear&&mode>=4){const bool highPathIsLive=remaining&&previous==ceiling;
            if(!highPathIsLive)warm(ceiling);
            mode=previous=ceiling;remaining=0;++switches;++safetyUpshifts;}
    }
    void automatic(const double* left,const double* right,const float* knees,int count) {
        if(ceiling==0){requested=0;safeFrames=0;return;}
        (void)count;applyObservation(observeFrame(left[0],right[0],knees[0]));
    }
#endif
    float value(int selected,int channel,int n,std::uint64_t start)const {
        const auto& delayed=history[(start+std::uint64_t(n)-32)&127];
        if(selected==0 || selected>=4){
            const double clipped=delayed.active?fatstackDynamics::softClip(float(delayed.input[channel]),delayed.knee):delayed.input[channel];
            const double post=delayed.post?fatstackDynamics::multiply(float(clipped),fatstackMath::decibels(-.1f)):clipped;
            return float(post*delayed.gain);
        }
        const float x=float(paths[std::size_t(selected-1)].output[channel][n]);
        const double y=fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f));
        return float(y*delayed.gain);
    }
    void change() {
        if(remaining||mode==requested)return;
        previous=mode;mode=requested;remaining=fadeFrames;++switches;
        warm(mode);
    }
public:
    void reserve(int capacity){for(auto& v:output)v.resize(std::size_t(capacity));}
    void prepare(int capacity,double rate){sampleRate=rate;interpolationBound=1;for(int i=0;i<3;++i){paths[std::size_t(i)].configure(2<<(i%3));interpolationBound=std::max(interpolationBound,paths[std::size_t(i)].interpolationL1);}reserve(capacity);reset(0);}
    void reset(int initial){history={};cursor=epochStart=0;mode=previous=requested=ceiling=initial;
#ifdef FATSTACK_ISLAND_AUTO
        initialLinearPermit=true;if(initial)mode=previous=requested=initial+3;
#endif
        remaining=writeOffset=0;
#ifdef FATSTACK_ISLAND_AUTO
        livedExtrema.reset();variationWindow.reset();certifiedFrames=0;
#endif
        safeFrames=replayFrames=switches=safetyUpshifts=0;selectedFrames={};for(auto& p:paths)p.reset();}
    void rateChanged(double rate){
#ifdef FATSTACK_ISLAND_AUTO
        rebuildQueues();
#endif
        sampleRate=rate;safeFrames=0;initialLinearPermit=false;
#ifdef FATSTACK_ISLAND_AUTO
        if(mode>=4){warm(ceiling);mode=previous=requested=ceiling;remaining=0;}
#endif
    }
    std::uint64_t monoSharedFrames() const {std::uint64_t sum=0;for(const auto& p:paths)sum+=p.sharedFrames;return sum;}
    void counters(std::uint64_t* values)const{for(int i=0;i<4;++i)values[i]=selectedFrames[std::size_t(i)];values[4]=switches;values[5]=replayFrames;values[6]=safetyUpshifts;}
    std::size_t storageBytes()const{std::size_t bytes=sizeof(*this);for(const auto& v:output)bytes+=v.capacity()*sizeof(float);for(const auto& p:paths)for(int c=0;c<2;++c)bytes+=p.up[c].storageBytes()+p.down[c].storageBytes();return bytes;}
    void bindOffOutput(float*const* destination,int count){if(ceiling==0)offOutput.bind(destination,std::size_t(count));else offOutput.clear();}
    void begin(int selected){const int next=std::clamp(selected,0,3);if(next!=ceiling){
#ifdef FATSTACK_ISLAND_AUTO
        rebuildQueues();
#endif
        const bool cold=initialLinearPermit&&cursor==0&&ceiling==0;ceiling=requested=next;safeFrames=0;warm(next);mode=previous=next;remaining=0;++switches;
#ifdef FATSTACK_ISLAND_AUTO
        initialLinearPermit=cold;if(cold&&next)mode=previous=requested=next+3;
#endif
        }writeOffset=0;}
    bool routeWithinCeiling()const{return (mode==0||((mode-1)%3+1)<=ceiling)&&(!remaining||previous==0||((previous-1)%3+1)<=ceiling);}
    int currentRoute()const{return mode;}
    void copy(float*const* destination,int count)const {if(offOutput.valid())return;for(int c=0;c<2;++c)std::copy(output[c].data(),output[c].data()+count,destination[c]);}
    static void observe(void* state,const double* left,const double* right,const float* knees,
                        const float* legacyL,const float* legacyR,const double* gains,bool active,bool post,int count){
        static_cast<FatstackLimiterIsland*>(state)->capture(left,right,knees,legacyL,legacyR,gains,active,post,count);
    }
    void capture(const double* left,const double* right,const float* knees,
                 const float* legacyL,const float* legacyR,const double* gains,bool active,bool post,int count){
        if(ceiling==0){renderSpan(left,right,knees,legacyL,legacyR,gains,active,post,count);return;}
        if(count>1){
            int done=0;
#ifdef FATSTACK_ISLAND_AUTO
            bool pending=false;Observation next{};
#endif
            while(done<count){
                int span=1;
#ifdef FATSTACK_ISLAND_AUTO
                const int fastSpan=std::min(64,count-done);
                if(!pending&&permitsLinear(left+done,right+done,knees+done,fastSpan)){
                    safeFrames+=std::uint64_t(fastSpan);certifiedFrames+=std::uint64_t(fastSpan);
                    for(int i=0;i<fastSpan;++i){const int j=done+i;(void)variationWindow.push({double(float(left[j])),double(float(right[j]))});const double peak=std::max(std::abs(left[j]),std::abs(right[j]));
                        if(!livedExtrema.appendCertified(peak,knees[j]))(void)livedExtrema.push(peak,knees[j],false,true);}
                    renderSpan(left+done,right+done,knees+done,legacyL+done,legacyR+done,gains+done,active,post,fastSpan,nullptr,true);
                    done+=fastSpan;continue;
                }
                std::array<Observation,64> observations;
                const int limit=std::min({64,count-done,remaining?remaining:64});
                int firstRequest=-1;
                for(int i=0;i<limit;++i){
                    const int j=done+i;
                    Observation o;
                    if(pending){o=next;pending=false;}
                    else o=observeFrame(left[j],right[j],knees[j]);
                    if(i==0)firstRequest=o.request;
                    if(o.request!=firstRequest){next=o;pending=true;break;}
                    observations[std::size_t(i)]=o;span=i+1;
                }
#else
                span=std::min(64,count-done);
#endif
                renderSpan(left+done,right+done,knees+done,legacyL+done,legacyR+done,gains+done,active,post,span
#ifdef FATSTACK_ISLAND_AUTO
                    ,observations.data()
#endif
                );
                done+=span;
            }
            return;
        }
        renderSpan(left,right,knees,legacyL,legacyR,gains,active,post,count);
    }
    void renderSpan(const double* left,const double* right,const float* knees,
                 const float* legacyL,const float* legacyR,const double* gains,bool active,bool post,int count
#ifdef FATSTACK_ISLAND_AUTO
                 ,const Observation* observations=nullptr,bool certifiedLinear=false
#endif
                 ){
        // Decide every current/past frame; one unchanged-route span never crosses
        // hold eligibility, safety request or an existing fade completion.
#ifdef FATSTACK_ISLAND_AUTO
        if(ceiling==0){requested=0;safeFrames=0;}
        else if(!certifiedLinear)for(int n=0;n<count;++n){if(observations)applyObservation(observations[n]);else automatic(left+n,right+n,knees+n,1);}
#endif
        change();
        selectedFrames[std::size_t(mode>3?mode-3:mode)]+=std::uint64_t(count);
        for(int n=0;n<count;++n){auto& f=history[(cursor+std::uint64_t(n))&127];f.input[0]=left[n];f.input[1]=right[n];f.legacy[0]=legacyL[n];f.legacy[1]=legacyR[n];f.knee=knees[n];f.gain=gains[n];f.active=active;f.post=post;}
#ifdef FATSTACK_ISLAND_SHADOW
        for(auto& path:paths)path.render(history,cursor,count);
#else
        if(mode && mode<4)paths[std::size_t(mode-1)].render(history,cursor,count);
        if(remaining&&previous&&previous<4&&previous!=mode)paths[std::size_t(previous-1)].render(history,cursor,count);
#endif
        for(int n=0;n<count;++n){const double fade=remaining?1-double(remaining)/fadeFrames:1;
            for(int c=0;c<2;++c){const float y=value(mode,c,n,cursor);
                (offOutput.valid()?offOutput.channel(std::size_t(c)):output[c].data())[std::size_t(writeOffset+n)]=remaining?float(value(previous,c,n,cursor)*(1-fade)+y*fade):y;}
            if(remaining)--remaining;
        }
        cursor+=std::uint64_t(count);writeOffset+=count;
    }
};
