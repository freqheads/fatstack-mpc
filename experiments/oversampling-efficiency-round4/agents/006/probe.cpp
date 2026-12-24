#include <dsp_lab/runtime_lived_unsafe_extrema.hpp>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
using namespace dsp_lab::runtime;
int main(){
 unsigned long long mismatch=0,frames=0,elisions=0,pushes=0,rebuilds=0,certified=0,naive=0;unsigned long long worstPending=0;
 for(int scenario=0;scenario<10;++scenario){
  MonotonicWindow<double,81> peaks;MonotonicWindow<float,81,std::less_equal<float>> knees;LivedUnsafeExtrema<double,float,81> candidate;
  for(int block=0;block<512;++block){
   const int count=1+(block*37)%64;worstPending=std::max(worstPending,(unsigned long long)count);
   for(int j=0;j<count;++j){const int t=block*64+j;double l=.001,r=-.002;float k=.9f;
    if(scenario==0 && t%1008<63)l=2;
    if(scenario==1 && t%2==0)r=-3;
    if(scenario==2 && t%97==0)l=1;
    if(scenario==3) {l=.7; k=(t%113<3)?.1f:.9f;}
    if(scenario==4) {r=t%101==0?2:.001;k=t%59==0?0:.9f;}
    if(scenario==5 && t%211==0)l=std::numeric_limits<double>::quiet_NaN();
    if(scenario==6 && t%307==0)r=std::numeric_limits<double>::infinity();
    if(scenario==7 && t%409==0)k=std::numeric_limits<float>::quiet_NaN();
    if(scenario==8) {l=t%131==0?-.0:.9;r=-l;k=1.2f;}
    if(scenario==9) {l=t<24000?.001:3; k=.045f;}
    const double p=std::max(std::abs(l),std::abs(r));const double high=peaks.push(p);const float low=std::min(1.f,knees.push(k));
    bool finite=std::isfinite(l)&&std::isfinite(r)&&std::isfinite(k);
    const bool expected=finite&&high*1.23<double(low)*.98;
    bool actual;
    // Model the established steady quiet permit only after 12000 observations.
    if(scenario==9 && frames>12000 && t<23000 && candidate.appendCertified(p,k)){actual=true;}
    else {auto x=candidate.push(p,k,finite&&!(p*1.23<double(std::min(1.f,k))*.98),finite);actual=!x.forcedNegative&&finite&&x.high*1.23<double(std::min(1.f,x.low))*.98;}
    mismatch+=expected!=actual;++frames;
   }
   // Committed consumer cursor advances here, AFTER all pending observations.
  }
  elisions+=candidate.elisions;pushes+=candidate.queuePushes;rebuilds+=candidate.rebuilds;certified+=candidate.certified;
 }
 std::printf("{\"frames\":%llu,\"mismatches\":%llu,\"elisions\":%llu,\"queue_pair_pushes\":%llu,\"rebuilds\":%llu,\"certified_appends\":%llu,\"max_pending\":%llu}\n",frames,mismatch,elisions,pushes,rebuilds,certified,worstPending);return mismatch?1:0;
}
