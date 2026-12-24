#include <dsp_lab/runtime_phase_step_bound.hpp>
#include "GuardbandCoefficients.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <vector>
int main(){
 long checks=0,violations=0,naiveFails=0,invalid=0,phaseEdges=0,automated=0;double maxActual=0,maxBound=0,maxLeak=0;
 for(int f:{2,4,8}){
  auto taps=fatstackGuardband::taps(f);std::vector<std::vector<double>> rows(f,std::vector<double>(33,0));
  for(int p=0;p<f;++p)for(std::size_t k=p;k<taps.size();k+=f)rows[p][k/f]=double(float(taps[k]*f));
  for(int p=0;p<f-1;++p){dsp_lab::runtime::PhaseStepBound bound(rows[p],rows[p+1]);maxLeak=std::max(maxLeak,std::abs(bound.dcLeak()));
   for(int c=0;c<2;++c)for(int scenario=0;scenario<7;++scenario){
    std::vector<double>x(1024,0);
    for(int n=32;n<896;++n){double v=0;
     if(scenario==1)v=c?-.73:.61;
     if(scenario==2||scenario==3||scenario==6)v=.72*std::sin(3.14159265358979323846*.973*n+(scenario==3?.47:0)+c*.31)+(c?-.19:.27);
     if(scenario==4)v=n==127?1:0;
     if(scenario==5)v=n==127?1:(n==128?-1:0);
     x[n]=v;
    }
    for(int n=0;n<1024;++n){double peak=0,slope=0,ya=0,yb=0;
     for(int k=0;k<33;++k){double v=n>=k?x[n-k]:0,old=n>=k+1?x[n-k-1]:0;peak=std::max(peak,std::abs(v));if(k<32)slope=std::max(slope,std::abs(v-old));ya+=rows[p][k]*v;yb+=rows[p+1][k]*v;}
     double b=bound.bound(peak,slope,x[n]),actual=std::abs(yb-ya);double slack=128*std::numeric_limits<double>::epsilon()*std::max(1.,peak)*(1+bound.coefficientL1());
     ++checks;if(actual>b+slack)++violations;if(actual>slope*bound.derivativeL1()+slack)++naiveFails;
     maxActual=std::max(maxActual,actual);maxBound=std::max(maxBound,b);
     if(scenario==6){double knee=n<511?.9:.1; (void)knee; ++automated;} // knee absent from linear step bound: never a clipping permit.
    }
   }
  }
  ++phaseEdges; // final adjacent wrap is rejected by caller: next input is unknown.
 }
 for(int i=0;i<4;++i)try{dsp_lab::runtime::PhaseStepBound b({1,2},{2,1});if(i==0)b.bound(-1,1,0);if(i==1)b.bound(1,-1,0);if(i==2)b.bound(1,1,2);if(i==3)b.bound(1,1,std::numeric_limits<double>::infinity());}catch(const std::invalid_argument&){++invalid;}
 char s[1024];std::snprintf(s,sizeof s,"{\"checks\":%ld,\"violations\":%ld,\"slope_only_negative_failures\":%ld,\"invalid_rejections\":%ld,\"causal_final_edges_excluded\":%ld,\"automation_observations_not_certified\":%ld,\"max_actual_step\":%.17g,\"max_bound\":%.17g,\"max_dc_leak\":%.17g}\n",checks,violations,naiveFails,invalid,phaseEdges,automated,maxActual,maxBound,maxLeak);std::fputs(s,stdout);std::fputs(s,stderr);return violations||!naiveFails||invalid!=4;
}
