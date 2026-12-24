// Fatstack-specific model counterexample; this is not a complete-plugin capture.
#include <dsp_lab/runtime_lti_variation_guard.hpp>
#include "GuardbandCoefficients.h"
#include <iostream>
#include <iomanip>
int main(){using namespace dsp_lab::runtime;auto taps=fatstackGuardband::taps(8);std::vector<float>up,down;for(double x:taps){up.push_back(float(x*8));down.push_back(float(x));}const auto model=makeLtiSecondDifferenceModel(up,down,8,32);
 std::cout<<std::setprecision(17);
 for(double delta:{.0001,.0002,.0003,.0004,.0005}){
  const auto frame=[&](int n){double value=.0001*std::exp(.025*n);if(n==0)value+=.0001*delta;return std::array<double,2>{double(float(value)),double(float(value*.79))};};
  VariationWindow<2,81>causal;int priorBad=0;for(int n=-2400;n<0;++n){auto prior=causal.push(frame(n));if(n>=-2000&&!model.allows(prior,2.5e-4,2e-5))++priorBad;}const auto current=causal.push(frame(0));
  VariationAccumulator<2>pooled;for(int n=-80;n<64;++n)pooled.push(frame(n));const auto whole=pooled.value();
  const bool own=model.allows(current,2.5e-4,2e-5),span=model.allows(whole,2.5e-4,2e-5);
  std::cout<<"{\"delta_fraction\":"<<delta<<",\"prior_2000_rejections\":"<<priorBad<<",\"own_allows\":"<<(own?"true":"false")<<",\"pooled_allows\":"<<(span?"true":"false")<<",\"current_bound\":"<<model.errorBound(current)<<",\"current_peak\":"<<current.peak<<",\"pooled_bound\":"<<model.errorBound(whole)<<",\"pooled_peak\":"<<whole.peak<<"}\n";
 }
}
