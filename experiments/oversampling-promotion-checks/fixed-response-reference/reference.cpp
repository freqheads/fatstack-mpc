#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <algorithm>
#include <cmath>
#include <vector>
// Fatstack-only reference policy: fixed Gaussian width32 base frames, cutoff
// .49/base sample; double clip law, captured Float knees. Length truncates a
// fixed kernel instead of stretching its window. Shared FIR/clip mechanisms.
extern "C" void reference(const double* input,const float* knees,double* output,
                           int frames,int factor,int support,double cutoff){
    std::vector<double> taps(std::size_t(support*factor+1));double sum=0;
    constexpr double pi=3.14159265358979323846;
    for(std::size_t k=0;k<taps.size();++k){
        double t=double(k)-double(taps.size()-1)/2;
        double fc=cutoff/factor;
        taps[k]=(t==0?2*fc:std::sin(2*pi*fc*t)/(pi*t))
            *std::exp(-.5*std::pow(t/(factor*32.0),2));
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
                double knee=double(knees[a])+(double(knees[b])-knees[a])*double(phase)/factor;
                high[std::size_t(n*factor+phase)]=dsp_lab::runtime::softClip(high[std::size_t(n*factor+phase)],knee);
            }
        }
        down.process(high.data(),low.data(),std::size_t(count*factor));
        for(int n=0;n<count;++n)output[start+n]=float(low[std::size_t(n)]);
    }
}
