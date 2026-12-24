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
#include <dsp_lab/runtime_stereo_equality_f32.hpp>
#include <array>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>

class FatstackLimiterIsland {
public:
    using Kernel=dsp_lab::runtime::CmsisFirF32;
    struct Frame {
        double input[2]{};
        float legacy[2]{};
        float knee=.9f;
        double gain=1;
        bool active=false,post=false;
    };
    struct Path {
        int factor=2;dsp_lab::runtime::StereoEqualitySinceResetF32 equality;std::uint64_t sharedFrames=0;
        double interpolationL1=1;
        std::array<dsp_lab::runtime::PolyphaseFirF32<Kernel>,2> up;
        std::array<Kernel,2> down;
        std::array<std::array<float,64>,2> output{};
        void configure(int f) {
            factor=f;auto taps=fatstackGuardband::taps(f);auto interpolation=taps;for(auto& t:interpolation)t*=f;
            for(auto& tap:interpolation)tap=double(float(tap));
            interpolationL1=1;
            for(int phase=0;phase<f;++phase){double sum=0;for(std::size_t k=std::size_t(phase);k<interpolation.size();k+=std::size_t(f))sum+=std::abs(interpolation[k]);interpolationL1=std::max(interpolationL1,sum);}
            std::vector<float> up32(interpolation.begin(),interpolation.end()),down32(taps.begin(),taps.end());
            for(int c=0;c<2;++c){up[c].configure(up32,unsigned(f),64);down[c].configure(down32,std::size_t(64*f),unsigned(f));}
        }
        void reset(){equality.resetAfterPairedStateReset();sharedFrames=0;for(int c=0;c<2;++c){up[c].reset();down[c].reset();}}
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
            if(equality.valid())for(int n=0;n<count;++n){float l=float(history[(start+n)&127].input[0]),r=float(history[(start+n)&127].input[1]);
                if(!equality.observe(l,r))break;}
            for(int c=0;c<2;++c){
                if(c==1 && equality.valid()){
                    bool copied=up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]);
                    if(copied){sharedFrames+=count;std::copy(output[0].begin(),output[0].begin()+count,output[1].begin());continue;}
                    equality.invalidate();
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
};
