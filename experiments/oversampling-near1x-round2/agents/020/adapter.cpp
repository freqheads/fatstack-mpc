#include <dsp_lab/runtime_cascade_f32.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <cmath>
#include <algorithm>
static std::array<std::vector<float>,3> design(){std::array<std::vector<float>,3> all;int sizes[]={33,33,65};for(int s=0;s<3;++s){int n=sizes[s];double sum=0;std::vector<double>h(n);for(int i=0;i<n;++i){double t=i-(n-1)/2;h[i]=(t==0?.5:std::sin(3.14159265358979323846*.5*t)/(3.14159265358979323846*t))*(.42-.5*std::cos(2*3.14159265358979323846*i/(n-1))+.08*std::cos(4*3.14159265358979323846*i/(n-1)));if(t!=0&&int(t)%2==0)h[i]=0;sum+=h[i];}for(auto v:h)all[s].push_back(float(v/sum));}return all;}
extern "C" void cascade(const float*x,float*y,int n,float knee){dsp_lab::runtime::Cascade3F32 p;p.configure(design());for(int i=0;i<n;i+=64)p.process(x+i,y+i,std::min(64,n-i),[knee](float v){return dsp_lab::runtime::softClip(v,knee);});}
extern "C" void base(const float*x,float*y,int n,float knee){for(int i=0;i<n;++i)y[i]=dsp_lab::runtime::softClip(x[i],knee);}
