#include <dsp_lab/runtime_retained_phase.hpp>
#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
extern "C" void render(const float* input,double* baseline,double* candidate,double* bound,double* blind,int frames,int factor,float knee,double budget,double gain,unsigned long long* counts){
 std::vector<float> taps(32*factor+1),it;double sum=0,pi=acos(-1.);
 for(int j=0;j<int(taps.size());++j){double t=j-16*factor,fc=.46/factor;double h=(t==0?2*fc:sin(2*pi*fc*t)/(pi*t))*(.42-.5*cos(2*pi*j/(taps.size()-1))+.08*cos(4*pi*j/(taps.size()-1)));taps[j]=float(h);sum+=h;}
 for(auto&h:taps)h=float(h/sum);it=taps;for(auto&h:it)h*=factor;
 std::vector<double> norms(factor),absT;double l1=0;
 for(size_t j=0;j<taps.size();++j){double a=abs(double(taps[j]));norms[j%factor]+=a;absT.push_back(a);l1+=a;}
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(it,factor,frames);
 dsp_lab::runtime::FirF32 da,db,dc;da.configure(taps,frames*factor,factor);db.configure(taps,frames*factor,factor);dc.configure(taps,frames*factor,factor);
 dsp_lab::runtime::FirF64 de;de.configure(absT,frames*factor,factor);
 std::vector<float> high(frames*factor),a(high.size()),b(high.size()),c(high.size()),oa(frames),ob(frames),oc(frames);std::vector<double> e(high.size()),oe(frames);
 up.process(input,high.data(),frames);
 double maxe=0;
 for(size_t j=0;j<high.size();++j){a[j]=dsp_lab::runtime::softClip(high[j],knee);auto q=dsp_lab::runtime::retainedTanhPhase(high[j],knee,norms[(factor-j%factor)%factor],factor,gain,budget,2e-7);
 if(q.skip){b[j]=high[j];e[j]=q.residualBound;++counts[1];}else{b[j]=a[j];++counts[0];}
 c[j]=(j%factor==0?a[j]:high[j]);
 if(std::abs(double(a[j])-b[j])>e[j])++counts[2];maxe=std::max(maxe,e[j]);}
 da.process(a.data(),oa.data(),a.size());db.process(b.data(),ob.data(),b.size());dc.process(c.data(),oc.data(),c.size());de.process(e.data(),oe.data(),e.size());
 // Bound orderedFloat MAC discrepancy to real convolution using gamma(2*taps), assuming finite clip outputs within1 and IEEE rounding, plus sample allowance.
 double u=0x1p-24,gamma=(2*taps.size()*u)/(1-2*taps.size()*u);
 for(int n=0;n<frames;++n){baseline[n]=gain*oa[n];candidate[n]=gain*ob[n];blind[n]=gain*oc[n];bound[n]=gain*(oe[n]+gamma*l1*(2+maxe));}
}
