#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#define FATSTACK_ISLAND_SHADOW 1
#include <cmath>
#include <cstdint>
#include <iostream>
#include <iomanip>
static bool certificate;
static uint64_t safeChunks,unsafeChunks,observations,violations,clippedUnsafe;
static double maxRatio=0;
static void observePhase(float x,float knee){
 if(certificate){++observations;maxRatio=std::max(maxRatio,std::abs(double(x))/knee);if(std::abs(x)>=knee)++violations;}
 else if(std::abs(x)>=knee)++clippedUnsafe;
}
#include "DynamicsMath.h"
#include "Instrumented.h"
int main(){
for(int variant=0;variant<3;++variant)for(int block:{1,37,64}){
 FatstackLimiterIsland a;a.prepare(64,48000);a.reset(3);
 FatstackLimiterIsland::Path impulse;impulse.configure(8);double u[64]{},ir[512]{};u[0]=1;impulse.up[0].process(u,ir,64);
 double left[64],right[64],gain[64];float knees[64],legacy[64]{};
 for(int t=0;t<22000;t+=block){int n=std::min(block,22000-t);a.begin(3);
  for(int j=0;j<n;++j){int q=t+j;float k=.9f;
   if(q>=14000&&q<17000)k=((q/33)&1)?.03125f:.9375f;
   else if(q>=17000)k=.03125f+float(q%65)*(.90625f/64);
   knees[j]=k;
   // Near-boundary signed FIR matched sequences, then hot failures and rapidly changing knees.
   double amplitude=(q<13000?.979999: q<14000?1.4:.979999)*double(k)/a.interpolationBound;
   int ix=(q%33)*8+(variant*3)%8;double sign=ir[std::min(ix,256)]<0?-1:1;
   left[j]=amplitude*(variant==0?sign:variant==1?((q&1)?-1:1):((q%127)==0?3:sign));
   right[j]=-left[j]*(variant==2?.99:1);gain[j]=1;
  }
  a.capture(left,right,knees,legacy,legacy,gain,true,false,n);
 }
}
std::cout<<std::setprecision(17)<<"{\"cases\":9,\"certified_chunks\":"<<safeChunks<<",\"rejected_chunks\":"<<unsafeChunks<<",\"certified_actual_phase_observations\":"<<observations<<",\"certificate_false_safe\":"<<violations<<",\"rejected_clipped_phases\":"<<clippedUnsafe<<",\"maximum_certified_abs_x_over_knee\":"<<maxRatio<<"}";
return violations?2:0;
}
