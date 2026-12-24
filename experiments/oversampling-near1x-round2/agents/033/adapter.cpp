#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_adaa1.hpp>
#include <algorithm>
#include <cmath>
#include <vector>
static double integral(double x,double k){double a=std::abs(x);if(a<=k)return .5*x*x;double s=1-k,z=(a-k)/s;return .5*k*k+k*(a-k)+s*s*dsp_lab::runtime::logCoshStable(z);}
extern "C" double antiderivative(double x,double k){return integral(x,k);}
extern "C" double value(double x,double k){return dsp_lab::runtime::softClip(float(x),float(k));}
extern "C" void render(const float* in,float* out,int frames,int factor,int adaa){
 std::vector<double> taps(32*factor+1);double sum=0;const double pi=std::acos(-1.);
 for(size_t i=0;i<taps.size();i++){double t=double(i)-double(taps.size()-1)/2,fc=.46/factor;taps[i]=(t==0?2*fc:std::sin(2*pi*fc*t)/(pi*t))*(.42-.5*std::cos(2*pi*i/(taps.size()-1))+.08*std::cos(4*pi*i/(taps.size()-1)));sum+=taps[i];}
 for(auto& v:taps)v/=sum;auto it=taps;for(auto& v:it)v*=factor;
 dsp_lab::runtime::PolyphaseFirF64<dsp_lab::runtime::FirF64> up; dsp_lab::runtime::FirF64 down;
 up.configure(it,factor,32);down.configure(taps,32*factor,factor);double previous=0;
 std::vector<double> x(32),hi(32*factor),lo(32);
 for(int start=0;start<frames;start+=32){int n=std::min(32,frames-start);for(int i=0;i<n;i++)x[i]=in[start+i];up.process(x.data(),hi.data(),n);
  for(int i=0;i<n*factor;i++){double a=hi[i];hi[i]=adaa?dsp_lab::runtime::adaaFirst(a,previous,[](double v){return integral(v,.7);},[](double v){return double(dsp_lab::runtime::softClip(float(v),.7f));}):dsp_lab::runtime::softClip(float(a),.7f);previous=a;}
  down.process(hi.data(),lo.data(),n*factor);for(int i=0;i<n;i++)out[start+i]=float(lo[i]);}
}
