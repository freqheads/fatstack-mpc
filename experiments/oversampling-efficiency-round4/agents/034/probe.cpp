#include <dsp_lab/runtime_biased_clip_interval.hpp>
#include <cmath>
#include <cstdio>
#include <limits>
#include <algorithm>
using namespace dsp_lab::runtime;
static long double oracle(long double x,long double k){const long double a=std::abs(x);if(a<=k)return x;return std::copysign(k+(1-k)*std::tanh((a-k)/(1-k)),x);}
int main(){
 unsigned long checks=0,violations=0,centerNegative=0,absentDcNegative=0,tighter=0,crossing=0;
 long double maxExcess=0;double maxTightRatio=1;
 const double biases[]={-2,-1.1,-.95,-.8,-.2,0,.2,.8,.95,1.1,2};
 const double radii[]={0,1e-8,.001,.03,.2,.8};const double knees[]={0,.25,.8,.9,.999};
 auto check=[&](double b,double r,double k,double x){auto q=biasedClipInterval(b,r,k);if(!q.valid){++violations;return;}const long double y=oracle(x,k);++checks;
  long double excess=std::max((long double)q.lower-y,y-(long double)q.upper);maxExcess=std::max(maxExcess,excess);if(excess>0)++violations;
  const double z=std::max(0.,(std::abs(b)-k)/(1-k));const double t=std::tanh(z),localL=1-t*t;
  const double mid=analyticSoftclip(b,k),pad=64*std::numeric_limits<double>::epsilon()*(1+std::abs(mid)+r);
  if(y<mid-localL*r-pad||y>mid+localL*r+pad)++centerNegative;
  if(r<k&&std::abs(double(y)-x)>1e-8)++absentDcNegative;
 };
 for(double b:biases)for(double r:radii)for(double k:knees){auto q=biasedClipInterval(b,r,k);if(q.lipschitz<1){++tighter;maxTightRatio=std::min(maxTightRatio,q.lipschitz);}if(std::max(0.,std::abs(b)-r)<=k&&std::abs(b)+r>k)++crossing;
  for(int i=0;i<=128;++i){double x=b+r*(2.*i/128-1);check(b,r,k,x);}}
 for(int i=0;i<4096;++i){double x=1.05+.31*std::sin(2*3.141592653589793*.473*i);check(1.05,.31,.8,x);}
 unsigned invalid=0;const double nan=std::numeric_limits<double>::quiet_NaN(),inf=std::numeric_limits<double>::infinity();
 const double bad[][3]={{nan,.1,.8},{0,inf,.8},{0,-.1,.8},{0,.1,nan},{0,.1,1},{0,.1,-.1},{16,1,.8},{0,.1,.9999999}};
 for(auto &v:bad)if(!biasedClipInterval(v[0],v[1],v[2]).valid)++invalid;
 // Fixed interval says nothing about an automated knee outside the declared k.
 const auto frozen=biasedClipInterval(1.05,0,.8);const auto changed=oracle(1.05,.95);bool kneeNegative=changed<frozen.lower||changed>frozen.upper;
 char report[1024];std::snprintf(report,sizeof(report),"{\"checks\":%lu,\"violations\":%lu,\"center_derivative_negative\":%lu,\"absent_dc_linear_negative\":%lu,\"tighter_intervals\":%lu,\"crossing_intervals\":%lu,\"minimum_L\":%.17g,\"max_positive_excess\":%.17Lg,\"invalid_rejections\":%u,\"automated_knee_outside_fixed_interval\":%s}\n",checks,violations,centerNegative,absentDcNegative,tighter,crossing,maxTightRatio,maxExcess,invalid,kneeNegative?"true":"false");std::fputs(report,stdout);std::fputs(report,stderr);
 return violations||invalid!=8||centerNegative==0||absentDcNegative==0||!kneeNegative;
}
