#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <cmath>
#include <vector>
#include <algorithm>
static std::vector<float> taps(float scale){std::vector<double> v(65);double sum=0;for(int i=0;i<65;i++){double t=i-32;v[i]=(t==0?.5:sin(M_PI*.5*t)/(M_PI*t))*(.42-.5*cos(2*M_PI*i/64)+.08*cos(4*M_PI*i/64));if(t!=0&&int(t)%2==0)v[i]=0;sum+=v[i];}std::vector<float> f;for(double x:v)f.push_back(float(scale*x/sum));return f;}
extern "C" int residual(const float*x,float*y,int n,float k,float*stats){dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;dsp_lab::runtime::FirF32 down;up.configure(taps(2),2,64);down.configure(taps(1),128,2);float hi[128],low[64];int count=0;float peak=0;for(int i=0;i<n;i+=64){int m=std::min(64,n-i);up.process(x+i,hi,m);for(int j=0;j<2*m;j++){peak=std::max(peak,std::abs(hi[j]));count+=std::abs(hi[j])>=k;hi[j]=dsp_lab::runtime::softClip(hi[j],k)-hi[j];}down.process(hi,low,2*m);for(int j=0;j<m;j++){int q=i+j-32;y[i+j]=(q>=0?x[q]:0)+low[j];}}stats[0]=float(count);stats[1]=peak;return 0;}
extern "C" void base(const float*x,float*y,int n,float k){for(int i=0;i<n;i++)y[i]=dsp_lab::runtime::softClip(x[i],k);}
