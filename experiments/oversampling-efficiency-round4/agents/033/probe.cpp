#include <dsp_lab/runtime_derivative_tail.hpp>
#include "GuardbandCoefficients.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <vector>
int main(){
 long checks=0,violations=0,tailNegative=0,quietTail=0,resets=0,rejects=0,poisonChecks=0;double maxActual=0,maxTail=0,maxExcess=0;
 for(int factor:{2,4,8}){
  auto taps=fatstackGuardband::taps(factor);
  for(int phase=0;phase<factor;++phase){std::vector<double> h(33,0);double l1=0;
   for(std::size_t k=phase;k<taps.size();k+=factor){h[k/factor]=double(float(taps[k]*factor));l1+=std::abs(h[k/factor]);}
   for(int channel=0;channel<2;++channel)for(int scenario=0;scenario<7;++scenario){
    dsp_lab::runtime::DerivativeTailEnvelope<33> envelope;envelope.configure(h);std::vector<double>x(2048,0);double previous=0,previousY=0;
    for(int n=32;n<1792;++n){
     if(scenario==1)x[n]=channel?-.7:.6;
     if(scenario==2)x[n]=n<1500?.8*std::sin(3.141592653589793*.979*n+channel*.37):0;
     if(scenario==3)x[n]=n==1500?(channel?-1.:1.):0;
     if(scenario==4)x[n]=(n==1500?1.:(n==1501?-1.:0))*(channel?-1:1);
     if(scenario==5)x[n]=n<1500?1e-9*(n-32):0;
     if(scenario==6)x[n]=n<1500?(.27+.51*std::sin(3.141592653589793*.933*n+channel*.71)):0;
    }
    for(int n=0;n<2048;++n){if(n==1024){envelope.reset();previous=previousY=0;++resets;}
     int epoch=n<1024?0:1024;double y=0,maxInput=0;
     for(int k=0;k<33;++k){double v=n-k>=epoch?x[n-k]:0;y+=h[k]*v;maxInput=std::max(maxInput,std::abs(v));}
     auto b=envelope.push(x[n]-previous,4);double actual=std::abs(y-previousY),slack=128*std::numeric_limits<double>::epsilon()*(1+l1*maxInput);
     ++checks;if(!b.valid||actual>b.total()+slack)++violations;
     if(actual>b.recent+slack)++tailNegative;
     if(x[n]==0&&previous==0&&b.tail>slack&&actual>b.recent+slack)++quietTail;
     maxActual=std::max(maxActual,actual);maxTail=std::max(maxTail,b.tail);maxExcess=std::max(maxExcess,actual-b.total());
     previous=x[n];previousY=y;
    }
   }
  }
 }
 using E=dsp_lab::runtime::DerivativeTailEnvelope<4>;
 for(int i=0;i<5;++i)try{E e;if(i==0)e.push(0,0);if(i==1)e.configure({});if(i==2)e.configure({1,2,3,4,5});if(i==3)e.configure({std::numeric_limits<double>::infinity()});if(i==4){e.configure({1});e.push(0,2);}}catch(const std::invalid_argument&){++rejects;}
 for(double invalid:{std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}){E e;e.configure({1,.5});if(!e.push(invalid,1).valid)++poisonChecks;if(!e.push(0,1).valid)++poisonChecks;e.reset();if(e.push(-0.,1).valid)++poisonChecks;}
 char s[2048];std::snprintf(s,sizeof s,"{\"checks\":%ld,\"violations\":%ld,\"recent_only_negative_failures\":%ld,\"zero_current_difference_tail_failures\":%ld,\"resets\":%ld,\"invalid_rejections\":%ld,\"poison_reset_checks\":%ld,\"max_derivative\":%.17g,\"max_tail_bound\":%.17g,\"max_raw_bound_excess\":%.17g}\n",checks,violations,tailNegative,quietTail,resets,rejects,poisonChecks,maxActual,maxTail,maxExcess);std::fputs(s,stdout);std::fputs(s,stderr);return violations||!tailNegative||!quietTail||rejects!=5||poisonChecks!=6;
}
