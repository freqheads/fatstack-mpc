#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
#include <algorithm>
using namespace dsp_lab::runtime;
extern "C" void render(const float*x,float*full,float*cheap,float*restored,float*negative,float*selected,int n,int f,float knee,double gain,unsigned long long*c){
 int t=32*f+1;std::vector<double>b(t);double s=0,pi=acos(-1.);for(int j=0;j<t;++j){double z=j-16*f,fc=.46/f;b[j]=(z==0?2*fc:sin(2*pi*fc*z)/(pi*z))*(.42-.5*cos(2*pi*j/(t-1))+.08*cos(4*pi*j/(t-1)));s+=b[j];}
 std::vector<float>u(t),d(t),composite(65,0),clip(n);double ul=0;for(int j=0;j<t;++j){d[j]=float(b[j]/s);u[j]=float(b[j]/s*f);}for(int phase=0;phase<f;++phase){double l=0;for(int j=phase;j<t;j+=f)l+=abs(double(u[j]));ul=std::max(ul,l);}for(int k=0;k<65;++k){double v=0;for(int j=0;j<t;++j){int z=k*f-j;if(z>=0&&z<t)v+=double(d[j])*u[z];}composite[k]=float(v);}
 PolyphaseFirF32<FirF32> up;up.configure(u,f,n);FirF32 down;down.configure(d,n*f,f);std::vector<float>hi(n*f);up.process(x,hi.data(),n);for(float&v:hi)v=softClip(v,knee);down.process(hi.data(),full,n*f);
 for(int j=0;j<n;++j)clip[j]=softClip(x[j],knee);FirF32 route;route.configure(composite,n);route.process(clip.data(),cheap,n);
 int event=n/2;std::vector<float>discard(64);for(int warm:{64,32}){route.reset();route.process(clip.data()+event-warm,discard.data(),warm);float*out=warm==64?restored:negative;std::copy(cheap,cheap+event,out);route.process(clip.data()+event,out+event,n-event);}
 // The selected rate remains the caller's f ceiling; cheap path uses its own composite response.
 for(int j=0;j<n;++j){double a=0;for(int k=std::max(0,j-64);k<=j;++k)a=std::max(a,abs(double(x[k])));bool identity=a*ul<=knee;selected[j]=identity?cheap[j]:full[j];if(identity)++c[0];if(restored[j]!=cheap[j])++c[1];if(negative[j]!=cheap[j])++c[2];full[j]=float(full[j]*gain);cheap[j]=float(cheap[j]*gain);restored[j]=float(restored[j]*gain);negative[j]=float(negative[j]*gain);selected[j]=float(selected[j]*gain);}
}
