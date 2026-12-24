#pragma once
#include <algorithm>
#include <cmath>
#include <limits>
namespace dsp_lab::runtime {
struct BiasedClipInterval { double lower=0,upper=0,lipschitz=1; bool valid=false; };
// Analytic tanh softclip model only, fixed knee per interval, no allocation/state.
inline double analyticSoftclip(double x,double knee) noexcept {
 const double a=std::abs(x);if(a<=knee)return x;
 return std::copysign(knee+(1-knee)*std::tanh((a-knee)/(1-knee)),x);
}
inline BiasedClipInterval biasedClipInterval(double bias,double radius,double knee) noexcept {
 if(!std::isfinite(bias)||!std::isfinite(radius)||!std::isfinite(knee)||radius<0||knee<0||knee>=1||1-knee<1e-6||std::abs(bias)+radius>16)return {};
 const double nearest=std::max(0.,std::abs(bias)-radius);
 double L=1;
 if(nearest>knee){const double u=(nearest-knee)/(1-knee);
  // sech^2(u)<=4exp(-2u); use 1 on extreme range rather than underflow a bound.
  if(u<=350)L=std::min(1.,4*std::exp(-2*u));
 }
 const double middle=analyticSoftclip(bias,knee);
 // Diagnostic numeric allowance, NOT a formal directed-rounding/libm guarantee.
 const double allowance=64*std::numeric_limits<double>::epsilon()*(1+std::abs(middle)+radius);
 return {middle-L*radius-allowance,middle+L*radius+allowance,L,true};
}
}
