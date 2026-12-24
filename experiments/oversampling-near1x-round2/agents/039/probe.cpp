#include <dsp_lab/runtime_selective_linear.hpp>
#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
#include <cassert>
extern "C" void render(const float* input,double* baseline,double* candidate,double* bounds,int frames,int factor,float knee,double budget,double gain,unsigned long long* counts){
 std::vector<float> taps(32*factor+1),interp; double sum=0; const double pi=std::acos(-1.);
 for(int j=0;j<int(taps.size());++j){double t=j-16*factor,fc=.46/factor; double h=(t==0?2*fc:std::sin(2*pi*fc*t)/(pi*t))*(.42-.5*std::cos(2*pi*j/(taps.size()-1))+.08*std::cos(4*pi*j/(taps.size()-1))); taps[j]=float(h);sum+=h;}
 for(auto& h:taps)h=float(h/sum);interp=taps;for(auto&h:interp)h*=factor;
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(interp,factor,frames);
 dsp_lab::runtime::FirF32 d0,d1;d0.configure(taps,frames*factor,factor);d1.configure(taps,frames*factor,factor);
 std::vector<double> absT;double l1=0;for(auto h:taps){absT.push_back(std::abs(double(h)));l1+=std::abs(double(h));}
 dsp_lab::runtime::FirF64 db;db.configure(absT,frames*factor,factor);
 std::vector<float> high(frames*factor),exact(high.size()),approx(high.size()),lo0(frames),lo1(frames);std::vector<double> errors(high.size()),lowbound(frames);
 up.process(input,high.data(),frames);
 // Endpoints are evaluated; odd samples only evaluated if interval guard fails.
 for(size_t j=0;j<high.size();j+=2){exact[j]=approx[j]=dsp_lab::runtime::softClip(high[j],knee);++counts[0];}
 for(size_t j=1;j<high.size();j+=2){
  exact[j]=dsp_lab::runtime::softClip(high[j],knee);
  bool ok=false;
  if(j+1<high.size()&&knee<1){auto q=dsp_lab::runtime::selectiveLinearContribution(high[j-1],high[j],high[j+1],exact[j-1],exact[j+1],.7698003589195011/(1-double(knee)),1e-6,budget/(gain*l1));
   if(q.eligible){approx[j]=float(q.estimate);errors[j]=q.bound;ok=true;++counts[1];}
  }
  if(!ok){approx[j]=exact[j];++counts[0];}
 }
 d0.process(exact.data(),lo0.data(),exact.size());d1.process(approx.data(),lo1.data(),approx.size());db.process(errors.data(),lowbound.data(),errors.size());
 for(int j=0;j<frames;++j){baseline[j]=gain*lo0[j];candidate[j]=gain*lo1[j];bounds[j]=gain*lowbound[j]+gain*4e-6;}
 // Negative control: unchecked neighboring-output average ignores actual middle input.
 counts[2]=0;for(size_t j=1;j+1<high.size();j+=2){float guess=.5f*(exact[j-1]+exact[j+1]);if(std::abs(guess-exact[j])>1e-3f)++counts[2];}
}
