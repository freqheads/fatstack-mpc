#pragma once
#include <vector>
#include <cmath>
#include <limits>
#include <stdexcept>
namespace dsp_lab { namespace runtime {
// Bound for two aligned FIR/nonlinearity/FIR paths on nested 4/8 grids.
// Nonlinearity must be 1-Lipschitz in signal, 2-Lipschitz in knee,
// and satisfy abs(phi(x,k)) <= abs(x), on a caller-validated domain.
struct PairedGridBound {
 double peakWeight=0,kneeSlopeWeight=0;
 static PairedGridBound configure(const std::vector<double>& low,const std::vector<double>& high){
  if(low.empty()||high.size()!=2*low.size()-1)throw std::invalid_argument("nested odd support required");
  for(double x:low)if(!std::isfinite(x))throw std::invalid_argument("finite coefficients");
  for(double x:high)if(!std::isfinite(x))throw std::invalid_argument("finite coefficients");
  PairedGridBound result;
  auto tap=[](const std::vector<double>& h,int i){return i>=0&&i<int(h.size())?h[std::size_t(i)]:0.;};
  const int support=int(high.size())/4+3;
  for(int m=0;m<int(low.size());++m){
   double l1=0;for(int r=0;r<support;++r)l1+=std::abs(4*tap(low,4*r-m));
   result.peakWeight+=std::abs(low[m]-tap(high,2*m)-tap(high,2*m+1))*l1;
  }
  for(int k=0;k<int(high.size());++k){
   const int m=k/2;double delta=0;
   for(int r=0;r<support;++r)delta+=std::abs(4*tap(low,4*r-m)-8*tap(high,8*r-k));
   result.peakWeight+=std::abs(high[k])*delta;
   if(k%2)result.kneeSlopeWeight+=std::abs(high[k])*.25; // 2*(1/8) base-frame separation
  }
  return result;
 }
 double error(double peak,double maxKneeSlope)const {
  if(!std::isfinite(peak)||!std::isfinite(maxKneeSlope)||peak<0||maxKneeSlope<0)return std::numeric_limits<double>::infinity();
  return peak*peakWeight+maxKneeSlope*kneeSlopeWeight;
 }
 bool permits(double peak,double slope,double callerBudget)const {
  return std::isfinite(callerBudget)&&callerBudget>=0&&error(peak,slope)<=callerBudget;
 }
};
}}
