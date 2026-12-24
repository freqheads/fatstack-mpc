#define FATSTACK_FIR_BACKEND 0
#include "DynamicsMath.h"
#include "Public.h"
#include <iostream>
#include <cassert>
#include <iomanip>
#include <fstream>
int main(){
 std::ofstream raw("/private/tmp/fatstack-swarm-032/cases.jsonl");raw<<std::setprecision(17);
 int cases=0, falseSafePeak=0,falseSafeL1=0, queueMismatch=0,impulseCases=0,impulseFalseSafe=0;
 double maxRatio=0, globalL1=1, l1s[3]{};
 for(int f:{2,4,8}){FatstackLimiterIsland::Path p;p.configure(f);l1s[f==2?0:f==4?1:2]=p.interpolationL1;globalL1=std::max(globalL1,p.interpolationL1);}
 for(int f:{2,4,8}){
  FatstackLimiterIsland::Path p;p.configure(f);
  double in[64]{},ir[512]{};in[0]=1;p.up[0].process(in,ir,64);
  // Actual FIR impulse response; construct phase-sign-aligned impulse trains.
  for(int phase=0;phase<f;++phase)for(int variant=0;variant<3;++variant){
   double x[64]{},y[512]{};double amplitude=.9*.98*.999;
   for(int k=0;k<33;++k){int q=phase+k*f;if(q>=32*f+1)continue;
    int at=32-k;
    x[at]=variant==0?(ir[q]<0?-amplitude:amplitude):variant==1?(at==16?amplitude:0):(at==15||at==16?amplitude:0);
   }
   p.up[0].reset();p.up[0].process(x,y,64);
   double peak=0,out=0;for(double v:x)peak=std::max(peak,std::abs(v));for(int i=0;i<64*f;++i)out=std::max(out,std::abs(y[i]));
   bool naive=peak<.9*.98, certified=peak*globalL1<.9*.98;
   raw<<"{\"factor\":"<<f<<",\"phase\":"<<phase<<",\"variant\":"<<variant<<",\"input_peak\":"<<peak<<",\"interpolated_peak\":"<<out<<",\"phase_L1_bound\":"<<peak*globalL1<<",\"peak_only_false_safe\":"<<(naive&&out>=.9?"true":"false")<<"}\n";
   if(naive&&out>=.9)++falseSafePeak;
   if(certified&&out>=.9)++falseSafeL1;
   maxRatio=std::max(maxRatio,out/peak);++cases;
   if(variant){++impulseCases;if(naive&&out>=.9)++impulseFalseSafe;}
   // Also prove the real bound accepts lower-amplitude inputs safely.
   double scale=.5/globalL1;for(double& v:x)v*=scale;
   p.up[0].reset();p.up[0].process(x,y,64);peak*=scale;out=0;for(int i=0;i<64*f;++i)out=std::max(out,std::abs(y[i]));
   assert(peak*globalL1<.9*.98);if(out>=.9)++falseSafeL1;++cases;
  }
 }
 std::cout<<std::setprecision(17)<<"{\"cases\":"<<cases<<",\"peak_only_false_safe\":"<<falseSafePeak<<",\"phase_L1_false_safe\":"<<falseSafeL1<<",\"single_or_double_impulse_cases\":"<<impulseCases<<",\"single_or_double_impulse_false_safe\":"<<impulseFalseSafe<<",\"maximum_observed_interpolation_gain\":"<<maxRatio<<",\"global_phase_L1\":"<<globalL1<<",\"factor_phase_L1\":["<<l1s[0]<<","<<l1s[1]<<","<<l1s[2]<<"]}";
 assert(falseSafePeak>0&&falseSafeL1==0);
}
