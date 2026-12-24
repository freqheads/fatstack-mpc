#include <dsp_lab/runtime_phase_l1_bound.hpp>
#include "GuardbandCoefficients.h"
#include <array>
#include <iostream>
#include <iomanip>
#include <limits>
int main(){
 std::cout<<std::setprecision(17)<<"{\"factors\":[";
 int violations=0,classificationChanges=0,unsafePermits=0;double global=0;
 std::array<double,3> bounds{};int j=0;
 for(int f:{2,4,8}){auto t=fatstackGuardband::taps(f);std::vector<float> a;for(double x:t)a.push_back(float(x*f));bounds[j++]=dsp_lab::runtime::interpolationPhaseL1Bound(a.data(),a.size(),f);global=std::max(global,bounds[j-1]);}
 j=0;unsigned decisions=0;
 for(int f:{2,4,8}){auto t=fatstackGuardband::taps(f);std::vector<float>a;for(double x:t)a.push_back(float(x*f));double b=bounds[j++];
  std::array<double,81> history{};std::array<float,81> knees{};knees.fill(1);double maximumRatio=0;
  for(int n=0;n<24000;++n){int pattern=(n/4000)%6;double x;
   if(pattern==0)x=.27+.21*std::sin(n*2.7);else if(pattern==1)x=(n&1)?.39:-.39;else if(pattern==2)x=n%127==0?1.:0.;else if(pattern==3)x=.001*std::sin(n*.07);else if(pattern==4)x=.22+.41*std::sin(n*2.99);else x=.5;
   history[n%81]=x;knees[n%81]=n%997<9?.07f:.9f;
   double peak=0;float knee=1;for(int k=0;k<81;++k){peak=std::max(peak,std::abs(history[k]));knee=std::min(knee,knees[k]);}
   bool old=peak*global<double(knee)*.98,now=peak*b<double(knee)*.98;classificationChanges+=(old!=now);++decisions;
   for(int phase=0;phase<f;++phase){double y=0;for(std::size_t k=phase;k<a.size();k+=f){int lag=int(k/f);y+=double(a[k])*history[(n-lag+8100)%81];}if(std::abs(y)>peak*b+1e-14)++violations;if(now&&std::abs(y)>=knee)++unsafePermits;if(peak)maximumRatio=std::max(maximumRatio,std::abs(y)/peak);}
  }
  if(j>1)std::cout<<",";std::cout<<"{\"factor\":"<<f<<",\"bound\":"<<b<<",\"maximum_observed_output_over_window_peak\":"<<maximumRatio<<"}";
 }
 int exceptions=0;float nan=std::numeric_limits<float>::quiet_NaN();try{dsp_lab::runtime::interpolationPhaseL1Bound(&nan,1,1);}catch(...){++exceptions;}try{dsp_lab::runtime::interpolationPhaseL1Bound(nullptr,0,0);}catch(...){++exceptions;}
 std::cout<<"],\"decisions\":"<<decisions<<",\"classification_changes\":"<<classificationChanges<<",\"triangle_bound_violations\":"<<violations<<",\"unsafe_permits\":"<<unsafePermits<<",\"invalid_plan_rejections\":"<<exceptions<<"}\n";
 return violations||classificationChanges||unsafePermits||exceptions!=2;
}
