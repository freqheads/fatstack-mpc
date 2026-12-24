#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_retained_phase.hpp>
#include <vector>
#include <cmath>
#include <algorithm>
struct Result{std::vector<float> y,linear;std::vector<double> residual,rounding;};
Result path(const float*x,int n,int f,float knee){
 std::vector<float> taps(32*f+1),it;double sum=0,pi=acos(-1.);
 for(int j=0;j<int(taps.size());++j){double t=j-16*f,fc=.46/f;double h=(t==0?2*fc:sin(2*pi*fc*t)/(pi*t))*(.42-.5*cos(2*pi*j/(taps.size()-1))+.08*cos(4*pi*j/(taps.size()-1)));taps[j]=float(h);sum+=h;}
 for(auto&h:taps)h=float(h/sum);it=taps;for(auto&h:it)h*=f;
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(it,f,n);
 dsp_lab::runtime::FirF32 down,linear;down.configure(taps,n*f,f);linear.configure(taps,n*f,f);
 std::vector<double>absT;double l1=0;for(float h:taps){absT.push_back(abs(double(h)));l1+=abs(double(h));}
 dsp_lab::runtime::FirF64 bound;bound.configure(absT,n*f,f);
 std::vector<float>hi(n*f),clipped(n*f);std::vector<double>envelope(n*f);up.process(x,hi.data(),n);
 std::vector<double> prefix(n);double maxhi=0,maxclip=0;for(int j=0;j<n*f;++j){clipped[j]=dsp_lab::runtime::softClip(hi[j],knee);auto q=dsp_lab::runtime::retainedTanhPhase(hi[j],knee,1,1,1,1,2e-7);envelope[j]=q.residualBound;maxhi=std::max(maxhi,abs(double(hi[j])));maxclip=std::max(maxclip,abs(double(clipped[j])));if(j%f==0)prefix[j/f]=maxhi+maxclip;}
 Result r;r.y.resize(n);r.linear.resize(n);r.residual.resize(n);down.process(clipped.data(),r.y.data(),clipped.size());linear.process(hi.data(),r.linear.data(),hi.size());bound.process(envelope.data(),r.residual.data(),envelope.size());
 double u=0x1p-24,gamma=(2*taps.size()*u)/(1-2*taps.size()*u);r.rounding.resize(n);for(int i=0;i<n;++i)r.rounding[i]=gamma*l1*prefix[i];return r;}
extern "C" void render(const float*x,double*o8,double*o4,double*selected,double*bound,double*negative,int n,float knee,double gain,double budget,unsigned long long*c){auto a=path(x,n,4,knee),b=path(x,n,8,knee);for(int i=0;i<n;++i){double e=gain*(abs(double(a.linear[i])-b.linear[i])+a.residual[i]+b.residual[i]+a.rounding[i]+b.rounding[i]);o8[i]=gain*b.y[i];o4[i]=gain*a.y[i];bound[i]=e;bool eligible=e<=budget;selected[i]=eligible?o4[i]:o8[i];if(eligible)++c[0];if(abs(o4[i]-o8[i])>e)++c[1];bool wrong=abs(x[i])<knee;negative[i]=wrong?o4[i]:o8[i];if(wrong&&abs(o4[i]-o8[i])>budget)++c[2];if(wrong&&!eligible)++c[3];}}
