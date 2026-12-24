#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
// Fatstack-specific coefficient recipe and production metadata convention.
extern "C" void render(const float*x,const float*k,float*y,float*residual,int n,int f){
 std::vector<double> h(32*f+1);double sum=0,pi=acos(-1.);
 for(int j=0;j<int(h.size());++j){double t=j-16*f,fc=.46/f;h[j]=(t==0?2*fc:sin(2*pi*fc*t)/(pi*t))*(.42-.5*cos(2*pi*j/(h.size()-1))+.08*cos(4*pi*j/(h.size()-1)));sum+=h[j];}
 std::vector<float> u(h.size()),d(h.size());for(int j=0;j<int(h.size());++j){d[j]=float(h[j]/sum);u[j]=float(h[j]/sum*f);}
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(u,f,n);dsp_lab::runtime::FirF32 down;down.configure(d,n*f,f);
 std::vector<float> hi(n*f),clip(n*f);up.process(x,hi.data(),n);
 for(int j=0;j<n*f;++j){int t=j/f-16,p=j%f;float a=t<0?.9f:k[t],b=t+1<0?.9f:k[t+1];float knee=float(double(a)+(double(b)-a)*double(p)/f);clip[j]=dsp_lab::runtime::softClip(hi[j],knee);residual[j]=clip[j]-hi[j];}down.process(clip.data(),y,n*f);
}
extern "C" void base(const float*x,const float*k,float*y,int n){for(int i=0;i<n;++i)y[i]=dsp_lab::runtime::softClip(x[i],k[i]);}
