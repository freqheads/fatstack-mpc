#include <dsp_lab/runtime_cascade_stages_f32.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <cmath>
#include <algorithm>
template<unsigned S>static std::array<std::vector<float>,S>design(const std::array<int,S>&sizes){std::array<std::vector<float>,S>a;for(unsigned s=0;s<S;++s){int n=sizes[s];double sum=0;std::vector<double>h(n);for(int i=0;i<n;++i){int t=i-(n-1)/2;double w=.42-.5*std::cos(2*3.14159265358979323846*i/(n-1))+.08*std::cos(4*3.14159265358979323846*i/(n-1));h[i]=(t==0?.5:std::sin(3.14159265358979323846*.5*t)/(3.14159265358979323846*t))*w;if(t&&t%2==0)h[i]=0;sum+=h[i];}for(double v:h)a[s].push_back(float(v/sum));}return a;}
template<unsigned S>void run(const float*x,float*y,int n,float k,const std::array<int,S>&sizes){dsp_lab::runtime::CascadeStagesF32<S>p;p.configure(design<S>(sizes));for(int i=0;i<n;i+=64)p.process(x+i,y+i,std::min(64,n-i),[k](float v){return dsp_lab::runtime::softClip(v,k);});}
extern "C" void cascade4(const float*x,float*y,int n,float k){run<2>(x,y,n,k,{49,33});}
extern "C" void cascade8(const float*x,float*y,int n,float k){run<3>(x,y,n,k,{49,17,33});}
extern "C" void base(const float*x,float*y,int n,float k){for(int i=0;i<n;++i)y[i]=dsp_lab::runtime::softClip(x[i],k);}
