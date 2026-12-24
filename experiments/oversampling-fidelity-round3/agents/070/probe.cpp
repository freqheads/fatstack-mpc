
#include "DynamicsMath.h"
#include "HighpassControl.h"
#include <dsp_lab/runtime_smoothing.hpp>
#include <cstdio>
#include <cstring>
#include <cstdint>
using dsp_lab::runtime::SmoothingForm;
// Plugin-specific reference policy: actual native retention, explicit rate ratio.
// At unity call the original function; never infer nominal seconds as coefficient.
double env(double state,float input,double ratio){
 if(ratio==1.)return fatstackDynamics::envelope(state,input);
 double target=fatstackDynamics::finiteSample(input);
 double d=std::pow(fatstackDynamics::decay(target>state),1./ratio);
 return dsp_lab::runtime::smooth<double,SmoothingForm::fusedDecay>(state,target,d);
}
float hpNative(float state,float target,float d){return std::fma(d,state-target,target);}
double hpReference(double state,float target,float native,double ratio){
 if(ratio==1.)return hpNative(float(state),target,native);
 return dsp_lab::runtime::smooth<double,SmoothingForm::fusedDecay>(state,target,std::pow(double(native),1./ratio));
}
int main(){
 for(double base:{44100.,48000.,96000.}) for(int ratio:{1,2,4,8,16,32}){
  double worst=0,baseExact=0;
  double a=0,b=0;
  // Mixed step/silence/recovery at identical physical base-frame boundaries.
  for(int n=0;n<12000;++n){float input=n<2500?1.f:n<8000?0.f:.25f;
   a=fatstackDynamics::envelope(a,input);
   for(int k=0;k<ratio;++k)b=env(b,input,ratio);
   worst=std::max(worst,std::abs(a-b));
   if(ratio==1 && std::memcmp(&a,&b,sizeof a))baseExact++;
  }
  float native=fatstackHighpass::controlDecay(base);double h=0;float hn=0,hf=0;
  float highFloat=float(std::pow(double(native),1./ratio));double wh=0,wf=0;
  for(int n=0;n<12000;++n){float t=n<4000?1.f:0.f;hn=hpNative(hn,t,native);
   for(int k=0;k<ratio;++k){h=hpReference(h,t,native,ratio);hf=hpNative(hf,t,highFloat);}
   wh=std::max(wh,std::abs(double(hn)-h));wf=std::max(wf,std::abs(double(hn)-hf));
  }
  // Use actual rounded native decay, not nominal .00269/.0329 times.
  double tauA=-1./(base*std::log(fatstackDynamics::decay(true)));
  double tauR=-1./(base*std::log(fatstackDynamics::decay(false)));
  double tauH=-1./(base*std::log(double(native)));
  double attack=0,release=1,hp=0;int ticks=int(std::llround(.01*base))*ratio;
  for(int n=0;n<ticks;++n){attack=env(attack,1.f,ratio);release=env(release,0.f,ratio);hp=hpReference(hp,1.f,native,ratio);}
  // Shared integer elapsed helper remains available for native sleeping cadence.
  double elapsed=dsp_lab::runtime::elapsedDecay(double(native),uint64_t(64));
  printf("%.0f %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n",base,ratio,worst,baseExact,wh,wf,tauA,tauR,tauH,attack,release,hp,elapsed);
 }
}
