#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <algorithm>
#include <cmath>
#include <vector>
// Fatstack-specific filter recipe and variable-knee phase convention. FIR
// mechanism is the existing shared DSP Lab implementation, not copied here.
extern "C" void reference(const double* input,const float* knees,double* output,
                           int frames,int factor,int support,double cutoff,int mode){
    std::vector<double> taps(std::size_t(support*factor+1));double sum=0;
    constexpr double pi=3.14159265358979323846;
    for(std::size_t k=0;k<taps.size();++k){
        double t=double(k)-double(taps.size()-1)/2;
        double fc=cutoff/factor;
        taps[k]=(t==0?2*fc:std::sin(2*pi*fc*t)/(pi*t))
            *(.42-.5*std::cos(2*pi*k/(taps.size()-1))+.08*std::cos(4*pi*k/(taps.size()-1)));
        sum+=taps[k];
    }
    for(auto& v:taps)v/=sum;
    auto interpolation=taps;for(auto& v:interpolation)v*=factor;
    dsp_lab::runtime::PolyphaseFirF64<dsp_lab::runtime::FirF64> up;
    dsp_lab::runtime::FirF64 down;
    up.configure(interpolation,unsigned(factor),32);
    down.configure(taps,std::size_t(32*factor),unsigned(factor));
    std::vector<double> high(std::size_t(32*factor)),low(32);
    for(int start=0;start<frames;start+=32){
        const int count=std::min(32,frames-start);
        up.process(input+start,high.data(),std::size_t(count));
        for(int n=0;n<count;++n){
            int a=std::max(0,start+n-support/2),b=std::max(0,start+n-support/2+1);
            for(int phase=0;phase<factor;++phase){
                float knee=mode==1?.95f:float(double(knees[a])+(double(knees[b])-knees[a])*double(phase)/factor);
                if(mode!=2) high[std::size_t(n*factor+phase)]=dsp_lab::runtime::softClip(float(high[std::size_t(n*factor+phase)]),knee);
            }
        }
        down.process(high.data(),low.data(),std::size_t(count*factor));
        for(int n=0;n<count;++n)output[start+n]=float(low[std::size_t(n)]);
    }
}
