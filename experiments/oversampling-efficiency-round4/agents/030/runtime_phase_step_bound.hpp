#pragma once
#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <vector>
namespace dsp_lab { namespace runtime {
// A real-arithmetic FIR model bound. Does not include implementation rounding.
class PhaseStepBound {
 double dc_=0,l1_=0,derivative_=0;
public:
 PhaseStepBound(const std::vector<double>& a,const std::vector<double>& b){
  if(a.empty()||a.size()!=b.size())throw std::invalid_argument("phase support mismatch");
  std::vector<double> d(a.size());
  for(std::size_t k=0;k<a.size();++k){if(!std::isfinite(a[k])||!std::isfinite(b[k]))throw std::invalid_argument("nonfinite coefficient");d[k]=b[k]-a[k];dc_+=d[k];l1_+=std::abs(d[k]);}
  double tail=0;for(std::size_t k=d.size();k-->1;){tail+=d[k];derivative_+=std::abs(tail);}
 }
 double bound(double peak,double slope,double anchor)const{
  if(!std::isfinite(peak)||!std::isfinite(slope)||!std::isfinite(anchor)||peak<0||slope<0||std::abs(anchor)>peak)throw std::invalid_argument("invalid observation");
  return std::min(peak*l1_,std::abs(dc_)*std::abs(anchor)+slope*derivative_);
 }
 double dcLeak()const{return dc_;} double coefficientL1()const{return l1_;} double derivativeL1()const{return derivative_;}
};
}}
