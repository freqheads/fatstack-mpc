#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_residual_adaa.hpp>
#include <vector>
#include <cmath>
#include <algorithm>
static std::vector<double> coefficients(int factor){std::vector<double> t(32*factor+1);double sum=0;constexpr double pi=3.14159265358979323846;for(size_t i=0;i<t.size();++i){double x=double(i)-double(t.size()-1)/2,fc=.46/factor;t[i]=(x==0?2*fc:std::sin(2*pi*fc*x)/(pi*x))*(.42-.5*std::cos(2*pi*i/(t.size()-1))+.08*std::cos(4*pi*i/(t.size()-1)));sum+=t[i];}for(auto&x:t)x/=sum;return t;}
// Fatstack-specific scaled-tanh residual and primitive, not a generic backend policy.
static double residual(double x){constexpr double k=double(.7f),s=1-k;double d=std::max(std::abs(x)-k,0.0);return (x<0?-1.0:1.0)*(s*std::tanh(d/s)-d);}
static double primitive(double x){constexpr double k=double(.7f),s=1-k;double d=std::max(std::abs(x)-k,0.0);return s*s*dsp_lab::runtime::stableLogCosh(d/s)-.5*d*d;}
extern "C" void render(const float*x,float*y,int n,int factor,int mode,int chunk){auto t=coefficients(factor),u=t;for(auto&v:u)v*=factor;dsp_lab::runtime::PolyphaseFirF64<dsp_lab::runtime::FirF64> up;dsp_lab::runtime::FirF64 down;up.configure(u,factor,chunk);down.configure(t,chunk*factor,factor);dsp_lab::runtime::ResidualAdaaFirstOrder adaa;std::vector<double> in(chunk),hi(chunk*factor),lo(chunk);for(int a=0;a<n;a+=chunk){int c=std::min(chunk,n-a);for(int i=0;i<c;++i)in[i]=x[a+i];up.process(in.data(),hi.data(),c);for(int i=0;i<c*factor;++i)hi[i]=mode?adaa.process(hi[i],residual,primitive,mode==2):dsp_lab::runtime::softClip(float(hi[i]),.7f);down.process(hi.data(),lo.data(),c*factor);for(int i=0;i<c;++i)y[a+i]=float(lo[i]);}}
extern "C" void base(const float*x,float*y,int n){for(int i=0;i<n;++i)y[i]=dsp_lab::runtime::softClip(x[i],.7f);}
extern "C" int contracts(){dsp_lab::runtime::ResidualAdaaFirstOrder a;auto r=[](double x){return x;};auto p=[](double x){return .5*x*x;};double prev=0;for(int i=0;i<10000;++i){double x=std::sin(.017*i);if(std::abs(a.process(x,r,p,true)-(x+prev))>1e-10)return 1;prev=x;}a.reset();if(a.process(1.,[](double){return 0.;},[](double){return 0.;},true)!=.5)return 2;return 0;}
