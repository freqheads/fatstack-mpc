#include <dsp_lab/runtime_automated_knee_budget.hpp>
#include <cmath>
#include <cstdio>
#include <limits>
#include <algorithm>
using dsp_lab::runtime::AutomatedKneeBudget;
static double clip(double x,double k){double a=std::abs(x);if(a<=k)return x;if(k==1.)return std::copysign(1.,x);return std::copysign(k+(1-k)*std::tanh((a-k)/(1-k)),x);}
static double q(double a,double b,double k0,double k1,unsigned n){double sum=0;for(unsigned i=0;i<=n;++i){double t=double(i)/n;double x=a+(b-a)*t,k=k0+(k1-k0)*t;sum+=(i==0||i==n?.5:1.)*clip(x,k);}return sum/n;}
int main(){unsigned checks=0,failures=0,negative=0,rejects=0;double maxResidual=0,maxRatio=0,maxExcess=0,dcWitness=0;
 for(unsigned family=0;family<4;++family)for(unsigned i=0;i<400;++i){
  double phase=double(i)*2.713;
  double a=family==0?.72:family==1?.23+.91*std::sin(phase):family==2?-.31+.89*std::sin(phase):1.2*std::sin(phase);
  double b=family==0?a:family==1?.23+.91*std::sin(phase+2.97):family==2?-.31+.89*std::sin(phase+3.13):1.2*std::sin(phase+.019);
  double k0=.01+.97*double(i%37)/36, k1=family==3?k0:(i%3==0?1.:(i%3==1?.001:.999));
  auto budget=AutomatedKneeBudget::evaluate(a,b,k0,k1,2,8);
  double residual=std::abs(q(a,b,k0,k1,2)-q(a,b,k0,k1,8));
  double tol=64*std::numeric_limits<double>::epsilon()*std::max({1.,budget.total,residual});
  ++checks;if(!budget.valid||residual>budget.total+tol)++failures;
  if(residual>budget.fixedKnee+tol)++negative;
  maxResidual=std::max(maxResidual,residual);maxExcess=std::max(maxExcess,residual-budget.total);
  if(budget.total>0)maxRatio=std::max(maxRatio,residual/budget.total);
  if(family==0)dcWitness=std::max(dcWitness,residual);
 }
 double nan=std::numeric_limits<double>::quiet_NaN(),inf=std::numeric_limits<double>::infinity();
 AutomatedKneeBudget bad[]={AutomatedKneeBudget::evaluate(nan,1,.5,.7,2,8),AutomatedKneeBudget::evaluate(0,inf,.5,.7,2,8),AutomatedKneeBudget::evaluate(0,1,0,.7,2,8),AutomatedKneeBudget::evaluate(0,1,1,.7,2,8),AutomatedKneeBudget::evaluate(0,1,.5,-.1,2,8),AutomatedKneeBudget::evaluate(0,1,.5,1.1,2,8),AutomatedKneeBudget::evaluate(0,1,.5,.7,0,8),AutomatedKneeBudget::evaluate(0,1,.5,.7,2,8,false)};
 for(auto v:bad){if(!v.valid)++rejects;else ++failures;}
 if(!negative||dcWitness<=0)++failures;
 char report[1024];std::snprintf(report,sizeof(report),"{\"checks\":%u,\"failures\":%u,\"omitted_knee_term_violations\":%u,\"invalid_rejections\":%u,\"max_residual\":%.17g,\"max_ratio_to_bound\":%.17g,\"max_excess\":%.17g,\"constant_input_knee_witness\":%.17g}\n",checks,failures,negative,rejects,maxResidual,maxRatio,maxExcess,dcWitness);
 std::fputs(report,stdout);std::fputs(report,stderr);
 return failures?1:0;
}
