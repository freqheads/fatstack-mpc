#include <dsp_lab/runtime_causal_crest_witness.hpp>
#include "GuardbandCoefficients.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <vector>
using W=dsp_lab::runtime::CausalCrestWitness;
int main(){
 long checks=0,falseBelow=0,falseAbove=0,below=0,above=0,unknown=0,naiveUnsafe=0,earlyAbove=0,products=0,invalid=0,hidden=0;
 double maxCrest=0,maxPeak=0;
 auto check=[&](const std::vector<double>& row,const std::vector<double>& x,double knee){
  W w(row);double y=0,peak=0;for(std::size_t j=0;j<x.size();++j){y+=row[j]*x[j];peak=std::max(peak,std::abs(x[j]));}
  double budget=256*std::numeric_limits<double>::epsilon()*std::max(1.,peak*w.coefficientL1());
  auto r=w.classify(x.data(),x.size(),knee,budget);++checks;products+=r.products;
  if(r.verdict==W::Verdict::below){++below;if(std::abs(y)>=knee)++falseBelow;}
  else if(r.verdict==W::Verdict::above){++above;if(r.products<x.size())++earlyAbove;if(std::abs(y)<=knee)++falseAbove;}
  else ++unknown;
  if(peak<knee&&std::abs(y)>knee){++naiveUnsafe;if(r.verdict==W::Verdict::above)++hidden;}
  maxCrest=std::max(maxCrest,std::abs(y));maxPeak=std::max(maxPeak,peak);
 };
 for(int factor:{2,4,8}){
  auto taps=fatstackGuardband::taps(factor);
  for(int phase=0;phase<factor;++phase){
   std::vector<double> row(33,0);for(std::size_t k=phase;k<taps.size();k+=factor)row[k/factor]=double(float(taps[k]*factor));
   for(int channel=0;channel<2;++channel)for(int scenario=0;scenario<6;++scenario){
    std::vector<double> signal(512,0);
    for(int n=64;n<448;++n){
     if(scenario==1)signal[n]=channel?-.71:.68;
     if(scenario==2||scenario==3||scenario==5)signal[n]=.81*std::sin(3.14159265358979323846*.881*n+(scenario==3?.91:.17)+channel*.38);
     if(scenario==4)signal[n]=(n==127?.81:(n==128?-.81:0));
    }
    for(int n=0;n<512;++n){std::vector<double>x(row.size(),0);for(std::size_t j=0;j<x.size();++j)if(n>=int(j))x[j]=signal[n-int(j)];check(row,x,scenario==5?(n<256?.9:.3):.9);}
   }
   for(int channel=0;channel<2;++channel)for(double amp:{.41,.71,.89}){std::vector<double>x(row.size());for(std::size_t j=0;j<x.size();++j)x[j]=std::copysign(amp,row[j])*(channel?-1:1);check(row,x,.9);}
  }
 }
 W w({.5,-.7,.2});std::vector<double>x{.1,.2,.3};
 for(int i=0;i<7;++i){auto v=x;double knee=.9,budget=0;const double* p=v.data();std::size_t count=v.size();if(i==0)v[1]=std::numeric_limits<double>::quiet_NaN();if(i==1)v[2]=std::numeric_limits<double>::infinity();if(i==2)knee=0;if(i==3)knee=std::numeric_limits<double>::infinity();if(i==4)budget=-1;if(i==5)p=nullptr;if(i==6)count=2;if(w.classify(p,count,knee,budget).verdict==W::Verdict::invalid)++invalid;}
 for(int i=0;i<2;++i)try{W bad(i==0?std::vector<double>{}:std::vector<double>{std::numeric_limits<double>::quiet_NaN()});}catch(const std::invalid_argument&){++invalid;}
 char s[2048];std::snprintf(s,sizeof s,"{\"checks\":%ld,\"false_below\":%ld,\"false_above\":%ld,\"model_below\":%ld,\"model_above\":%ld,\"undecided_fallback\":%ld,\"naive_samplepeak_unsafe\":%ld,\"hidden_crest_rejected\":%ld,\"early_above\":%ld,\"partial_dot_products\":%ld,\"invalid_rejections\":%ld,\"max_direct_crest\":%.17g,\"max_input_peak\":%.17g}\n",checks,falseBelow,falseAbove,below,above,unknown,naiveUnsafe,hidden,earlyAbove,products,invalid,maxCrest,maxPeak);
 std::fputs(s,stdout);std::fputs(s,stderr);return falseBelow||falseAbove||!naiveUnsafe||hidden!=naiveUnsafe||invalid!=9;
}
