#pragma once
#include <cmath>
#include <cstddef>
#include <vector>
namespace dsp_lab { namespace runtime {
// Explicit finite FIR plan. Setup only; no allocations or state in query.
class FirDifferenceEnvelope {
 long double sum_=0,moment_=0;bool valid_=false;
public:
 bool configure(const std::vector<float>& coefficients,std::size_t anchor){
  valid_=false;sum_=moment_=0;
  if(coefficients.empty()||anchor>=coefficients.size())return false;
  for(std::size_t j=0;j<coefficients.size();++j){
   if(!std::isfinite(coefficients[j]))return false;
   sum_+=coefficients[j];
   moment_+=std::abs(static_cast<long double>(coefficients[j]))*static_cast<long double>(j>anchor?j-anchor:anchor-j);
  }
  valid_=std::isfinite(sum_)&&std::isfinite(moment_);return valid_;
 }
 bool bound(long double anchorValue,long double adjacentDifference,long double& amplitude,long double& excursion)const{
  if(!valid_||!std::isfinite(anchorValue)||!std::isfinite(adjacentDifference)||adjacentDifference<0)return false;
  excursion=adjacentDifference*moment_;amplitude=std::abs(sum_*anchorValue)+excursion;
  return std::isfinite(amplitude)&&std::isfinite(excursion);
 }
 long double coefficientSum()const{return sum_;}
};
}}
