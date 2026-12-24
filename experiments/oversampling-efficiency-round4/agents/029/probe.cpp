#include <dsp_lab/runtime_fir_difference_envelope.hpp>
#include "GuardbandCoefficients.h"
#include <iostream>
#include <iomanip>
#include <sstream>
#include <limits>
#include <algorithm>
using dsp_lab::runtime::FirDifferenceEnvelope;
int main(){
 unsigned long checks=0,violations=0,naiveUnsafe=0,correctUnsafe=0,invalid=0;long double maxExcess=0,maxAmplitude=0;
 for(int factor:{2,4,8}){
  auto taps=fatstackGuardband::taps(factor);
  for(int phase=0;phase<factor;++phase){
   std::vector<float>a;for(std::size_t j=phase;j<taps.size();j+=factor)a.push_back(float(taps[j]*factor));
   const std::size_t anchor=std::min<std::size_t>(16,a.size()-1);FirDifferenceEnvelope plan;if(!plan.configure(a,anchor))return 2;
   for(int c=0;c<2;++c)for(int scenario=0;scenario<8;++scenario)for(int n=0;n<1024;++n){
    std::vector<long double>x(a.size());
    for(std::size_t j=0;j<x.size();++j){long double t=n-static_cast<long double>(j),s=c?-.7L:1.L;
     switch(scenario){case 0:x[j]=0;break;case 1:x[j]=2*s;break;case 2:x[j]=.01L*s;break;case 3:x[j]=s*(1.3L+.6L*std::sin(.91L*t));break;case 4:x[j]=((n+int(j))&1)?1.2L:-1.2L;break;case 5:x[j]=t>=128&&t<768?s*1.4L*std::sin(.7L*t):0;break;case 6:x[j]=-2*s;break;default:x[j]=s*(.1L+1.e-7L*t);}
    }
    long double d=0,y=0;for(std::size_t j=0;j<x.size();++j){y+=a[j]*x[j];if(j)d=std::max(d,std::abs(x[j]-x[j-1]));}
    long double b=0,e=0;if(!plan.bound(x[anchor],d,b,e))return 3;
    long double excess=std::abs(y)-b;maxExcess=std::max(maxExcess,excess);maxAmplitude=std::max(maxAmplitude,std::abs(y));
    // 64 long-double epsilon allowance is diagnostic, not a product gate.
    if(excess>64*std::numeric_limits<long double>::epsilon()*(1+b))++violations;
    if(e<.9L*.98L && std::abs(y)>=.9L)++naiveUnsafe;
    if(b<.9L*.98L && std::abs(y)>=.9L)++correctUnsafe;
    ++checks;
   }
  }
 }
 FirDifferenceEnvelope p;long double b=0,e=0;
 invalid+=!p.bound(0,0,b,e);invalid+=!p.configure({},0);invalid+=!p.configure({1},1);invalid+=!p.configure({std::numeric_limits<float>::quiet_NaN()},0);
 p.configure({1},0);invalid+=!p.bound(0,-1,b,e);invalid+=!p.bound(std::numeric_limits<long double>::infinity(),0,b,e);invalid+=!p.bound(0,std::numeric_limits<long double>::quiet_NaN(),b,e);
 std::ostringstream report;report<<std::setprecision(20)<<"{\"checks\":"<<checks<<",\"bound_violations\":"<<violations<<",\"naive_difference_unsafe\":"<<naiveUnsafe<<",\"dc_aware_unsafe\":"<<correctUnsafe<<",\"invalid_rejections\":"<<invalid<<",\"max_excess\":"<<maxExcess<<",\"max_amplitude\":"<<maxAmplitude<<"}\n";
 std::cout<<report.str();std::cerr<<report.str();
 return violations||correctUnsafe||naiveUnsafe==0||invalid!=7;
}
