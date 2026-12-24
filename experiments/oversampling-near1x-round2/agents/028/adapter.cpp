#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
#include <algorithm>
// Fatstack-specific Blackman recipe/unequal topology; shared FIR algorithms unchanged.
static std::vector<double> coefficients(int support,int factor) {
 std::vector<double> taps(support*factor+1); double sum=0;constexpr double pi=3.14159265358979323846;
 for(size_t i=0;i<taps.size();++i){double t=double(i)-double(taps.size()-1)/2,fc=.46/factor;taps[i]=(t==0?2*fc:std::sin(2*pi*fc*t)/(pi*t))*(.42-.5*std::cos(2*pi*i/(taps.size()-1))+.08*std::cos(4*pi*i/(taps.size()-1)));sum+=taps[i];}
 for(auto& t:taps)t/=sum;return taps;
}
extern "C" void render(const float* input,float* output,int frames,int factor,int upSupport,int downSupport,int chunk){
 auto u=coefficients(upSupport,factor),d=coefficients(downSupport,factor);for(auto&v:u)v*=factor;
 dsp_lab::runtime::PolyphaseFirF64<dsp_lab::runtime::FirF64> up; dsp_lab::runtime::FirF64 down;
 up.configure(u,factor,chunk);down.configure(d,chunk*factor,factor);std::vector<double> in(chunk),hi(chunk*factor),lo(chunk);
 for(int start=0;start<frames;start+=chunk){int count=std::min(chunk,frames-start);for(int i=0;i<count;++i)in[i]=input[start+i];up.process(in.data(),hi.data(),count);
 for(int i=0;i<count*factor;++i)hi[i]=dsp_lab::runtime::softClip(float(hi[i]),.7f);
 down.process(hi.data(),lo.data(),count*factor);for(int i=0;i<count;++i)output[start+i]=float(lo[i]);}
}
extern "C" void base(const float* x,float* y,int n){for(int i=0;i<n;++i)y[i]=dsp_lab::runtime::softClip(x[i],.7f);}
