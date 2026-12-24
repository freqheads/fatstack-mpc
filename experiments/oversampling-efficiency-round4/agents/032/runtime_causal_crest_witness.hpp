#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <stdexcept>
#include <vector>
namespace dsp_lab { namespace runtime {
// Diagnostic finite-FIR model classification, NOT a production rounding certificate.
class CausalCrestWitness {
 std::vector<double> a_; double l1_=0;
public:
 enum class Verdict { below, above, undecided, invalid };
 struct Result { Verdict verdict; std::size_t products; double lower,upper; };
 explicit CausalCrestWitness(std::vector<double> a):a_(std::move(a)) {
  if(a_.empty())throw std::invalid_argument("empty coefficient row");
  for(double v:a_){if(!std::isfinite(v))throw std::invalid_argument("nonfinite coefficient");l1_+=std::abs(v);}
  if(!std::isfinite(l1_))throw std::invalid_argument("unbounded coefficient sum");
 }
 double coefficientL1()const{return l1_;}
 Result classify(const double* newestFirst,std::size_t count,double knee,double errorBudget)const {
  const auto invalid=Result{Verdict::invalid,0,0,0};
  if(!newestFirst||count!=a_.size()||!(knee>0)||!std::isfinite(knee)||!(errorBudget>=0)||!std::isfinite(errorBudget))return invalid;
  double peak=0;for(std::size_t j=0;j<count;++j){if(!std::isfinite(newestFirst[j]))return invalid;peak=std::max(peak,std::abs(newestFirst[j]));}
  const double upper=peak*l1_+errorBudget;
  if(!std::isfinite(upper))return invalid;
  if(upper<knee)return {Verdict::below,0,0,upper};
  double partial=0,remaining=l1_;
  for(std::size_t j=0;j<count;++j){
   partial+=a_[j]*newestFirst[j];remaining=std::max(0.,remaining-std::abs(a_[j]));
   const double lower=std::max(0.,std::abs(partial)-peak*remaining-errorBudget);
   if(lower>knee)return {Verdict::above,j+1,lower,upper};
  }
  const double lo=std::max(0.,std::abs(partial)-errorBudget),hi=std::abs(partial)+errorBudget;
  if(hi<knee)return {Verdict::below,count,lo,hi};
  return {Verdict::undecided,count,lo,hi};
 }
};
}}
