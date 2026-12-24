#include <dsp_lab/runtime_near_mono.hpp>
#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
extern "C" void render(const float* left,const float* right,double* baseline,double* candidate,double* blind,double* bound,int frames,int factor,double gain,double budget,unsigned long long* counts){
 std::vector<float> taps(32*factor+1),it;double sum=0,pi=acos(-1.);
 for(int j=0;j<int(taps.size());++j){double t=j-16*factor,fc=.46/factor,h=(t==0?2*fc:sin(2*pi*fc*t)/(pi*t))*(.42-.5*cos(2*pi*j/(taps.size()-1))+.08*cos(4*pi*j/(taps.size()-1)));taps[j]=float(h);sum+=h;}
 for(auto&h:taps)h=float(h/sum);it=taps;for(auto&h:it)h*=factor;
 double l1=0;std::vector<double> at;for(float h:taps){l1+=std::abs(double(h));at.push_back(std::abs(double(h)));}
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> ul,ur;ul.configure(it,factor,frames);ur.configure(it,factor,frames);
 dsp_lab::runtime::FirF32 dl,dr,dc,dn;for(auto*f:{&dl,&dr,&dc,&dn})f->configure(taps,frames*factor,factor);
 dsp_lab::runtime::FirF64 de;de.configure(at,frames*factor,factor);
 int hi=frames*factor;std::vector<float> l(hi),r(hi),cl(hi),cr(hi),cc(hi),cn(hi),ol(frames),orr(frames),oc(frames),on(frames);std::vector<double> e(hi),oe(frames);
 ul.process(left,l.data(),frames);ur.process(right,r.data(),frames);
 for(int j=0;j<hi;++j){cl[j]=dsp_lab::runtime::softClip(l[j],.7f);cr[j]=dsp_lab::runtime::softClip(r[j],.7f);
  auto q=dsp_lab::runtime::nearMonoResidual(l[j],r[j],.7,l1,gain,budget,6e-7);
  cn[j]=float(r[j]+float(cl[j]-l[j]));
  if(q.share){cc[j]=cn[j];e[j]=q.bound;++counts[0];}else{cc[j]=cr[j];++counts[1];}
  if(std::abs(double(cc[j])-cr[j])>e[j])++counts[2];
 }
 dl.process(cl.data(),ol.data(),hi);dr.process(cr.data(),orr.data(),hi);dc.process(cc.data(),oc.data(),hi);dn.process(cn.data(),on.data(),hi);de.process(e.data(),oe.data(),hi);
 double u=0x1p-24,gamma=2*taps.size()*u/(1-2*taps.size()*u);
 for(int j=0;j<frames;++j){baseline[2*j]=candidate[2*j]=blind[2*j]=gain*ol[j];baseline[2*j+1]=gain*orr[j];candidate[2*j+1]=gain*oc[j];blind[2*j+1]=gain*on[j];bound[j]=gain*(oe[j]+gamma*l1*4);}
}
